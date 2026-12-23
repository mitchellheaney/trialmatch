from collections.abc import Sequence
from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client import models as qm

from trialmatch_agent.ctgov import TrialPage
from trialmatch_agent.encoders.embedding_spec import CURRENT_SPEC
from trialmatch_agent.encoders.trial_text import TrialText
from trialmatch_agent.evals.index import build_eval_index
from trialmatch_agent.evals.trec.snapshot import clinical_study_to_trial
from trialmatch_agent.qdrant.collection import alias_target, collection_name
from trialmatch_agent.qdrant.points import TrialPoint

FIXTURES = Path(__file__).parent / "fixtures" / "trec"
COLLECTION = collection_name(CURRENT_SPEC)


class FakeEncoder:
    def embed_trials(self, texts: Sequence[TrialText]) -> list[Any]:
        return [[1.0] + [0.0] * 767 for _ in texts]

    def embed_queries(self, queries: Sequence[str]) -> list[Any]:
        raise AssertionError("the build never embeds queries")


class FakeSparse:
    def embed_trials(self, texts: Sequence[TrialText]) -> list[qm.SparseVector]:
        return [qm.SparseVector(indices=[1], values=[1.0]) for _ in texts]

    def embed_queries(self, queries: Sequence[str]) -> list[qm.SparseVector]:
        raise AssertionError("the build never embeds queries")


def pages() -> list[TrialPage]:
    trials = [
        clinical_study_to_trial((FIXTURES / f"{nct_id}.xml").read_bytes())
        for nct_id in ("NCT00002814", "NCT00004364", "NCT00156780")
    ]
    return [
        TrialPage(trials=trials[:2], skipped=1),
        TrialPage(trials=trials[2:], skipped=0),
    ]


def test_build_indexes_every_trial_and_points_the_alias(
    client: QdrantClient,
) -> None:
    wanted = {"NCT00002814", "NCT00004364", "NCT00156780", "NCT00000102"}

    summary = build_eval_index(
        client,
        pages(),
        wanted,
        dense=FakeEncoder(),
        sparse=FakeSparse(),
        batch_size=2,
    )

    assert summary.collection == COLLECTION
    assert (summary.indexed, summary.skipped) == (3, 1)
    assert summary.missing_judged == 1
    assert summary.missing_judged_sample == ["NCT00000102"]
    assert alias_target(client) == COLLECTION
    points, _ = client.scroll(COLLECTION, limit=10, with_vectors=True)
    stored = {TrialPoint.model_validate(p.payload).nct_id: p for p in points}
    assert stored.keys() == wanted - {"NCT00000102"}
    assert all(set(p.vector or {}) == {"dense", "bm25"} for p in points)


def test_rebuild_into_the_same_qdrant_converges(client: QdrantClient) -> None:
    wanted = {"NCT00002814", "NCT00004364", "NCT00156780"}
    for _ in range(2):
        summary = build_eval_index(
            client, pages(), wanted, dense=FakeEncoder(), sparse=FakeSparse()
        )

    assert (summary.indexed, summary.missing_judged) == (3, 0)
    assert client.count(COLLECTION).count == 3
