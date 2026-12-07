from pathlib import Path

import pytest
from qdrant_client import models as qm

from trialmatch_agent.encoders.bm25 import Bm25Encoder
from trialmatch_agent.encoders.trial_text import TrialText

# english.txt from Qdrant/bm25 at the pinned revision, so the tests run offline.
PINNED_BM25_FILES = Path(__file__).parent / "fixtures" / "bm25"

DIABETES = TrialText(
    title="Glucose control in type 2 diabetes",
    body="Conditions: Type 2 Diabetes\nInterventions: Metformin",
)
ASTHMA = TrialText(
    title="Inhaled steroids for asthma",
    body="Conditions: Asthma\nInterventions: Budesonide",
)


@pytest.fixture(scope="module")
def bm25() -> Bm25Encoder:
    return Bm25Encoder(PINNED_BM25_FILES)


def overlap(a: qm.SparseVector, b: qm.SparseVector) -> set[int]:
    return set(a.indices) & set(b.indices)


def assert_well_formed(vector: qm.SparseVector) -> None:
    assert vector.indices
    assert len(vector.indices) == len(vector.values)
    assert len(set(vector.indices)) == len(vector.indices)


def test_trial_vectors_come_back_one_per_trial_in_order(bm25: Bm25Encoder) -> None:
    diabetes, asthma = bm25.embed_trials([DIABETES, ASTHMA])
    [query] = bm25.embed_queries(["budesonide"])

    assert_well_formed(diabetes)
    assert_well_formed(asthma)
    assert overlap(query, asthma)
    assert not overlap(query, diabetes)


def test_a_term_only_in_the_body_is_indexed(bm25: Bm25Encoder) -> None:
    [trial] = bm25.embed_trials([DIABETES])
    [query] = bm25.embed_queries(["metformin"])

    assert overlap(query, trial)


def test_inflected_query_terms_match_the_trial(bm25: Bm25Encoder) -> None:
    [trial] = bm25.embed_trials([ASTHMA])
    [query] = bm25.embed_queries(["Inhaled steroid"])

    assert set(query.indices) <= set(trial.indices)


def test_query_terms_weigh_one_and_stopwords_are_dropped(bm25: Bm25Encoder) -> None:
    [with_stopwords, bare] = bm25.embed_queries(
        ["the metformin for the diabetes", "metformin diabetes"]
    )

    assert_well_formed(bare)
    assert bare.values == [1.0, 1.0]
    assert sorted(with_stopwords.indices) == sorted(bare.indices)


def test_trial_weights_are_term_frequencies_not_query_weights(
    bm25: Bm25Encoder,
) -> None:
    [trial] = bm25.embed_trials([TrialText(title="asthma asthma cough", body="")])

    weights = sorted(trial.values)
    assert len(weights) == 2
    assert weights[0] < weights[1]


def test_empty_batches_give_no_vectors(bm25: Bm25Encoder) -> None:
    assert bm25.embed_trials([]) == []
    assert bm25.embed_queries([]) == []
