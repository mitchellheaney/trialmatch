import datetime
import time
from collections.abc import Sequence
from typing import Any

import modal
import pytest

from trialmatch_agent.config import get_settings
from trialmatch_agent.encoders.bm25 import pinned_bm25
from trialmatch_agent.encoders.trial_text import TrialText
from trialmatch_agent.models import (
    PatientProfile,
    PatientSex,
    StatedAge,
    Trial,
    TrialSex,
)
from trialmatch_agent.qdrant.client import make_qdrant_client
from trialmatch_agent.rerank import TOP_TRIALS, rerank
from trialmatch_agent.retrieve import CANDIDATES, retrieve

QUERIES = ["metastatic breast cancer", "HER2 positive", "postmenopausal woman"]
PROFILE = PatientProfile(
    stated_age=None,
    sex=None,
    conditions=["breast cancer"],
    key_findings=[],
    search_queries=QUERIES,
)


def trial(n: int) -> Trial:
    return Trial(
        nct_id=f"NCT{n:08d}",
        title=f"Trial {n}",
        conditions=["Breast Cancer"],
        interventions=["Trastuzumab"],
        summary=f"Summary of trial {n}.",
        eligibility_text="Inclusion Criteria:\n* Breast cancer",
        min_age_years=None,
        max_age_years=None,
        sex=TrialSex.ALL,
        status="RECRUITING",
        last_updated=datetime.date(2026, 1, 15),
    )


def text(t: Trial) -> str:
    return TrialText.from_trial(t).as_text()


class RerankerFake:
    """Scores each (query, trial text) pair from a table, recording every call."""

    def __init__(self, scores: Sequence[tuple[Trial, Sequence[float]]]) -> None:
        self._scores = {
            (query, text(t)): per_query[i]
            for t, per_query in scores
            for i, query in enumerate(QUERIES)
        }
        self.calls: list[tuple[str, list[str]]] = []

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        self.calls.append((query, list(documents)))
        return [self._scores[(query, d)] for d in documents]


def ids(trials: list[Trial]) -> list[str]:
    return [t.nct_id for t in trials]


def test_a_trial_best_on_one_query_outranks_one_middling_on_all() -> None:
    middling, specialist = trial(1), trial(2)
    fake = RerankerFake([(middling, [5.0, 5.0, 5.0]), (specialist, [0.0, 0.0, 9.0])])

    ranked = rerank(fake, PROFILE, [middling, specialist])

    assert ids(ranked) == ids([specialist, middling])


def test_keeps_the_top_trials_of_the_candidates_best_first() -> None:
    candidates = [trial(n) for n in range(CANDIDATES)]
    fake = RerankerFake([(t, [float(n)] * 3) for n, t in enumerate(candidates)])

    ranked = rerank(fake, PROFILE, candidates)

    assert ids(ranked) == ids(candidates[::-1][:TOP_TRIALS])


def test_tied_trials_keep_their_retrieval_order() -> None:
    first, best, third, fourth = trial(1), trial(2), trial(3), trial(4)
    fake = RerankerFake(
        [
            (first, [1.0, 0.0, 0.0]),
            (best, [2.0, 0.0, 0.0]),
            (third, [0.0, 1.0, 0.0]),
            (fourth, [0.0, 0.0, 1.0]),
        ]
    )

    ranked = rerank(fake, PROFILE, [first, best, third, fourth])

    assert ids(ranked) == ids([best, first, third, fourth])


def test_scores_every_query_against_every_trials_text() -> None:
    candidates = [trial(n) for n in range(3)]
    fake = RerankerFake([(t, [0.0, 0.0, 0.0]) for t in candidates])

    rerank(fake, PROFILE, candidates)

    assert fake.calls == [(query, [text(t) for t in candidates]) for query in QUERIES]


def test_no_candidates_makes_no_reranker_call() -> None:
    fake = RerankerFake([])

    assert rerank(fake, PROFILE, []) == []
    assert fake.calls == []


class DeployedEncoders:
    """The deployed Modal GPU class, as a DenseEncoder and a Reranker."""

    def __init__(self) -> None:
        self._encoders = modal.Cls.from_name("trialmatch-agent", "Encoders")()

    def embed_trials(self, texts: Sequence[Any]) -> list[list[float]]:
        raise AssertionError("retrieval never embeds trials")

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = self._encoders.embed_queries.remote(list(queries))
        return vectors

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        scores: list[float] = self._encoders.rerank.remote(query, list(documents))
        return scores


@pytest.mark.live
def test_live_rerank_of_retrieved_candidates() -> None:
    patient = PatientProfile(
        stated_age=StatedAge(years=58, months=0, weeks=0, days=0),
        sex=PatientSex.FEMALE,
        conditions=["metastatic breast cancer"],
        key_findings=["HER2 positive", "liver metastases", "prior trastuzumab"],
        search_queries=[
            "HER2-positive metastatic breast cancer",
            "breast cancer liver metastases after trastuzumab",
            "postmenopausal woman advanced breast cancer second-line therapy",
        ],
    )
    encoders = DeployedEncoders()
    qdrant = make_qdrant_client(get_settings())
    try:
        candidates = retrieve(qdrant, patient, dense=encoders, sparse=pinned_bm25())
    finally:
        qdrant.close()

    started = time.perf_counter()
    ranked = rerank(encoders, patient, candidates)
    elapsed = time.perf_counter() - started

    retrieval_rank = {t.nct_id: i + 1 for i, t in enumerate(candidates)}
    print(f"rerank of {len(candidates)} candidates took {elapsed:.2f}s")
    for t in ranked:
        print(t.nct_id, f"(retrieval #{retrieval_rank[t.nct_id]})", t.title)
    assert len(ranked) == TOP_TRIALS
    assert len(set(ids(ranked))) == TOP_TRIALS
    assert set(ids(ranked)) <= set(ids(candidates))
