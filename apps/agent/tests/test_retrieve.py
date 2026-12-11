import datetime
from collections.abc import Sequence
from typing import Any

import modal
import pytest
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from trialmatch_agent.config import get_settings
from trialmatch_agent.encoders.bm25 import pinned_bm25
from trialmatch_agent.encoders.embedding_spec import CURRENT_SPEC
from trialmatch_agent.models import (
    PatientProfile,
    PatientSex,
    StatedAge,
    Trial,
    TrialSex,
)
from trialmatch_agent.qdrant.client import make_qdrant_client
from trialmatch_agent.qdrant.collection import ensure_collection, point_alias
from trialmatch_agent.qdrant.points import TrialPoint, point_id
from trialmatch_agent.retrieve import CANDIDATES, retrieve

QUERIES = ["metastatic breast cancer", "HER2 positive", "postmenopausal woman"]
SEEN = datetime.datetime(2026, 12, 4, 6, 0, tzinfo=datetime.UTC)


def trial(
    nct_id: str,
    min_age: float | None,
    max_age: float | None,
    sex: TrialSex = TrialSex.ALL,
) -> Trial:
    return Trial(
        nct_id=nct_id,
        title=f"Trial {nct_id}",
        conditions=["Breast Cancer"],
        interventions=["Drug"],
        summary="A trial.",
        eligibility_text="Inclusion Criteria:\n* Breast cancer",
        min_age_years=min_age,
        max_age_years=max_age,
        sex=sex,
        status="RECRUITING",
        last_updated=datetime.date(2026, 1, 15),
    )


ANY_AGE = trial("NCT00000001", None, None)
ADULTS_TO_65 = trial("NCT00000002", 18.0, 65.0)
CHILDREN = trial("NCT00000003", None, 17.0)
WOMEN = trial("NCT00000004", 18.0, None, TrialSex.FEMALE)
MEN = trial("NCT00000005", 18.0, None, TrialSex.MALE)
OVER_70 = trial("NCT00000006", 70.0, None)
TRIALS = [ANY_AGE, ADULTS_TO_65, CHILDREN, WOMEN, MEN, OVER_70]


def profile(age: int | None, sex: PatientSex | None) -> PatientProfile:
    return PatientProfile(
        stated_age=None
        if age is None
        else StatedAge(years=age, months=0, weeks=0, days=0),
        sex=sex,
        conditions=["breast cancer"],
        key_findings=[],
        search_queries=QUERIES,
    )


def dense_vector(slot: int) -> list[float]:
    return [1.0 if i == slot else 0.0 for i in range(768)]


def sparse_vector(term: int) -> qm.SparseVector:
    return qm.SparseVector(indices=[term], values=[1.0])


class DenseFake:
    def embed_trials(self, texts: Sequence[Any]) -> list[list[float]]:
        raise AssertionError("retrieval never embeds trials")

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        return [dense_vector(QUERIES.index(query)) for query in queries]


class SparseFake:
    def embed_trials(self, texts: Sequence[Any]) -> list[qm.SparseVector]:
        raise AssertionError("retrieval never embeds trials")

    def embed_queries(self, queries: Sequence[str]) -> list[qm.SparseVector]:
        return [sparse_vector(QUERIES.index(query)) for query in queries]


def point(
    t: Trial, dense: list[float] | None = None, terms: tuple[int, ...] = (99,)
) -> qm.PointStruct:
    return qm.PointStruct(
        id=point_id(t.nct_id),
        vector={
            "dense": dense or dense_vector(767),
            "bm25": qm.SparseVector(indices=list(terms), values=[1.0] * len(terms)),
        },
        payload=TrialPoint.from_trial(t, SEEN).model_dump(mode="json"),
    )


def index(client: QdrantClient, points: list[qm.PointStruct]) -> None:
    collection = ensure_collection(client, CURRENT_SPEC).collection
    point_alias(client, collection)
    client.upsert(collection, points)


def run(client: QdrantClient, patient: PatientProfile) -> list[Trial]:
    return retrieve(client, patient, dense=DenseFake(), sparse=SparseFake())


@pytest.mark.parametrize(
    ("years", "months", "expected"),
    [
        (17, 6, [ANY_AGE, CHILDREN]),
        (17, 11, [ANY_AGE, CHILDREN]),
        (18, 0, [ANY_AGE, ADULTS_TO_65, WOMEN, MEN]),
    ],
    ids=["17y6m", "17y11m", "18y"],
)
def test_an_age_maximum_admits_the_patient_until_their_next_birthday(
    client: QdrantClient, years: int, months: int, expected: list[Trial]
) -> None:
    index(client, [point(t) for t in TRIALS])
    patient = profile(None, None).model_copy(
        update={"stated_age": StatedAge(years=years, months=months, weeks=0, days=0)}
    )

    found = run(client, patient)

    assert sorted(found, key=lambda t: t.nct_id) == expected


@pytest.mark.parametrize(
    ("age", "sex", "expected"),
    [
        (65, PatientSex.FEMALE, [ANY_AGE, ADULTS_TO_65, WOMEN]),
        (65, PatientSex.MALE, [ANY_AGE, ADULTS_TO_65, MEN]),
        (65, PatientSex.OTHER, [ANY_AGE, ADULTS_TO_65, WOMEN, MEN]),
        (65, None, [ANY_AGE, ADULTS_TO_65, WOMEN, MEN]),
        (10, None, [ANY_AGE, CHILDREN]),
        (None, PatientSex.FEMALE, [ANY_AGE, ADULTS_TO_65, CHILDREN, WOMEN, OVER_70]),
        (None, PatientSex.OTHER, TRIALS),
        (None, None, TRIALS),
    ],
)
def test_returns_only_trials_whose_age_and_sex_limits_admit_the_patient(
    client: QdrantClient,
    age: int | None,
    sex: PatientSex | None,
    expected: list[Trial],
) -> None:
    index(client, [point(t) for t in TRIALS])

    found = run(client, profile(age, sex))

    assert sorted(found, key=lambda t: t.nct_id) == expected


def test_a_trial_bm25_finds_for_every_query_outranks_a_dense_only_match(
    client: QdrantClient,
) -> None:
    near_every_query = [1.0, 1.0, 1.0] + [0.0] * 765
    index(
        client,
        [point(ANY_AGE, dense=near_every_query), point(WOMEN, terms=(0, 1, 2))],
    )

    found = run(client, profile(None, None))

    assert [t.nct_id for t in found] == [WOMEN.nct_id, ANY_AGE.nct_id]


def test_fuses_a_dense_and_a_bm25_search_for_every_query(
    client: QdrantClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    index(client, [point(t) for t in TRIALS])
    requests: list[dict[str, Any]] = []
    query_points = client.query_points

    def recording(*args: Any, **kwargs: Any) -> qm.QueryResponse:
        requests.append(kwargs)
        return query_points(*args, **kwargs)

    monkeypatch.setattr(client, "query_points", recording)

    run(client, profile(None, None))

    [request] = requests
    assert request["query"] == qm.FusionQuery(fusion=qm.Fusion.RRF)
    searched = [(p.using, p.query) for p in request["prefetch"]]
    assert sorted(searched, key=str) == sorted(
        [("dense", dense_vector(i)) for i in range(len(QUERIES))]
        + [("bm25", sparse_vector(i)) for i in range(len(QUERIES))],
        key=str,
    )


class DeployedEncoders:
    """The deployed Modal GPU class, as a DenseEncoder."""

    def __init__(self) -> None:
        self._encoders = modal.Cls.from_name("trialmatch-agent", "Encoders")()

    def embed_trials(self, texts: Sequence[Any]) -> list[list[float]]:
        raise AssertionError("retrieval never embeds trials")

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = self._encoders.embed_queries.remote(list(queries))
        return vectors


@pytest.mark.live
def test_live_retrieve_for_a_trec_style_patient() -> None:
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
    qdrant = make_qdrant_client(get_settings())
    try:
        found = retrieve(
            qdrant, patient, dense=DeployedEncoders(), sparse=pinned_bm25()
        )
    finally:
        qdrant.close()

    for t in found[:5]:
        print(t.nct_id, t.min_age_years, t.max_age_years, t.sex, t.title)
    assert len(found) == CANDIDATES
    assert all(t.min_age_years is None or t.min_age_years <= 58 for t in found)
    assert all(t.max_age_years is None or t.max_age_years >= 58 for t in found)
    assert all(t.sex in (TrialSex.FEMALE, TrialSex.ALL) for t in found)
