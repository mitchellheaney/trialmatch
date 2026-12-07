import copy
import datetime
import json
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import httpx
import pytest
from qdrant_client import QdrantClient
from qdrant_client import models as qm
from qdrant_client.http.exceptions import UnexpectedResponse

from trialmatch_agent.ctgov import make_ctgov_client
from trialmatch_agent.encoders.embedding_spec import CURRENT_SPEC, EmbeddingSpec
from trialmatch_agent.encoders.trial_text import TrialText
from trialmatch_agent.qdrant.collection import (
    ALIAS,
    AliasBlockedError,
    alias_target,
    collection_name,
)
from trialmatch_agent.qdrant.points import TrialPoint
from trialmatch_agent.sync import SyncSummary, sync

FIXTURES = Path(__file__).parent / "fixtures" / "ctgov"
COLLECTION = collection_name(CURRENT_SPEC)
DAY_1 = datetime.datetime(2026, 12, 4, 6, 0, tzinfo=datetime.UTC)
DAY_2 = DAY_1 + datetime.timedelta(days=1)


def recorded_studies() -> list[dict[str, Any]]:
    """The five recorded recruiting studies, as CT.gov returns them."""
    return [
        study
        for name in ("recruiting_page1.json", "recruiting_page2.json")
        for study in json.loads((FIXTURES / name).read_text())["studies"]
    ]


def nct_id(study: dict[str, Any]) -> str:
    nct: str = study["protocolSection"]["identificationModule"]["nctId"]
    return nct


def edited(study: dict[str, Any], **status_or_summary: str) -> dict[str, Any]:
    study = copy.deepcopy(study)
    section = study["protocolSection"]
    if "summary" in status_or_summary:
        section["descriptionModule"]["briefSummary"] = status_or_summary["summary"]
    if "last_updated" in status_or_summary:
        section["statusModule"]["lastUpdatePostDateStruct"]["date"] = status_or_summary[
            "last_updated"
        ]
    return study


class FakeCtGov:
    """Serves studies two per page; totalCount defaults to how many there are."""

    def __init__(
        self, studies: Sequence[dict[str, Any]], total_count: int | None = None
    ) -> None:
        self.studies = list(studies)
        self.total_count = len(studies) if total_count is None else total_count
        self.requests = 0
        self.client = make_ctgov_client(httpx.MockTransport(self._handle))

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests += 1
        start = int(request.url.params.get("pageToken", "0"))
        end = start + 2
        body: dict[str, Any] = {"studies": self.studies[start:end]}
        if start == 0:
            body["totalCount"] = self.total_count
        if end < len(self.studies):
            body["nextPageToken"] = str(end)
        return httpx.Response(200, json=body)


class CountingEncoder:
    """Fake dense and sparse encoder that counts the trials it embeds."""

    def __init__(self, fail_after: int | None = None) -> None:
        self.embedded: list[str] = []
        self.fail_after = fail_after

    def embed_trials(self, texts: Sequence[TrialText]) -> list[Any]:
        if self.fail_after is not None and len(self.embedded) >= self.fail_after:
            raise RuntimeError("encoder crashed")
        self.embedded.extend(text.title for text in texts)
        return [[1.0] + [0.0] * 767 for _ in texts]

    def embed_queries(self, queries: Sequence[str]) -> list[Any]:
        raise AssertionError("the sync never embeds queries")


class SparseFake:
    def embed_trials(self, texts: Sequence[TrialText]) -> list[qm.SparseVector]:
        return [qm.SparseVector(indices=[1], values=[1.0]) for _ in texts]

    def embed_queries(self, queries: Sequence[str]) -> list[qm.SparseVector]:
        raise AssertionError("the sync never embeds queries")


def run(
    client: QdrantClient,
    ctgov: FakeCtGov,
    *,
    at: datetime.datetime,
    encoder: CountingEncoder | None = None,
    spec: EmbeddingSpec = CURRENT_SPEC,
    sleeps: list[float] | None = None,
) -> SyncSummary:
    return sync(
        client,
        ctgov.client,
        dense=encoder or CountingEncoder(),
        sparse=SparseFake(),
        spec=spec,
        now=lambda: at,
        batch_size=2,
        sleep=(sleeps if sleeps is not None else []).append,
    )


def stored(client: QdrantClient, collection: str = COLLECTION) -> dict[str, Any]:
    points, _ = client.scroll(collection, limit=100, with_vectors=True)
    return {TrialPoint.model_validate(p.payload).nct_id: p for p in points if p.payload}


def last_seen(client: QdrantClient) -> set[datetime.datetime]:
    return {
        TrialPoint.model_validate(p.payload).last_seen_at
        for p in stored(client).values()
    }


def test_backfill_embeds_every_trial_and_points_the_alias(
    client: QdrantClient, caplog: pytest.LogCaptureFixture
) -> None:
    studies = recorded_studies()
    encoder = CountingEncoder()

    with caplog.at_level(logging.INFO, logger="trialmatch_agent.sync"):
        summary = run(client, FakeCtGov(studies), at=DAY_1, encoder=encoder)

    assert summary.collection == COLLECTION
    assert (summary.total_count, summary.fetched, summary.new) == (5, 5, 5)
    assert (summary.updated, summary.unchanged, summary.deleted) == (0, 0, 0)
    assert summary.alias_moved and not summary.sweep_skipped
    assert alias_target(client) == COLLECTION
    assert len(encoder.embedded) == 5
    points = stored(client)
    assert points.keys() == {nct_id(s) for s in studies}
    point = next(iter(points.values()))
    assert set(point.vector) == {"dense", "bm25"}
    assert last_seen(client) == {DAY_1}
    [line] = [
        r.getMessage() for r in caplog.records if r.name == "trialmatch_agent.sync"
    ]
    assert json.loads(line) | {"duration_ms": 0} == {
        "step": "sync",
        **summary.model_dump(mode="json"),
        "duration_ms": 0,
    }


def test_rerun_embeds_nothing_and_refreshes_payloads(client: QdrantClient) -> None:
    studies = recorded_studies()
    run(client, FakeCtGov(studies), at=DAY_1)
    # last_updated is not hashed, so it changes the payload but not the vectors.
    studies[0] = edited(studies[0], last_updated="2026-12-04")
    encoder = CountingEncoder()

    summary = run(client, FakeCtGov(studies), at=DAY_2, encoder=encoder)

    assert encoder.embedded == []
    assert (summary.new, summary.updated, summary.unchanged) == (0, 0, 5)
    assert not summary.alias_moved
    assert last_seen(client) == {DAY_2}
    payload = TrialPoint.model_validate(stored(client)[nct_id(studies[0])].payload)
    assert payload.last_updated == datetime.date(2026, 12, 4)


def test_changed_trial_is_re_embedded(client: QdrantClient) -> None:
    studies = recorded_studies()
    run(client, FakeCtGov(studies), at=DAY_1)
    studies[2] = edited(studies[2], summary="A rewritten summary.")
    encoder = CountingEncoder()

    summary = run(client, FakeCtGov(studies), at=DAY_2, encoder=encoder)

    assert len(encoder.embedded) == 1
    assert (summary.new, summary.updated, summary.unchanged) == (0, 1, 4)
    payload = TrialPoint.model_validate(stored(client)[nct_id(studies[2])].payload)
    assert payload.summary == "A rewritten summary."


def test_trial_that_stopped_recruiting_is_swept(client: QdrantClient) -> None:
    studies = recorded_studies()
    run(client, FakeCtGov(studies), at=DAY_1)
    closed = studies.pop(1)

    summary = run(client, FakeCtGov(studies), at=DAY_2)

    assert summary.deleted == 1
    assert nct_id(closed) not in stored(client)
    assert len(stored(client)) == 4


def test_short_fetch_skips_the_sweep(
    client: QdrantClient, caplog: pytest.LogCaptureFixture
) -> None:
    studies = recorded_studies()
    run(client, FakeCtGov(studies), at=DAY_1)
    closed = studies.pop(1)

    summary = run(client, FakeCtGov(studies, total_count=100), at=DAY_2)

    assert summary.sweep_skipped
    assert summary.deleted == 0
    assert nct_id(closed) in stored(client)
    assert alias_target(client) == COLLECTION
    assert [r.levelno for r in caplog.records if r.name == "trialmatch_agent.sync"] == [
        logging.ERROR
    ]


def test_short_fetch_into_a_fresh_collection_keeps_it_off_the_alias(
    client: QdrantClient,
) -> None:
    summary = run(client, FakeCtGov(recorded_studies(), total_count=6), at=DAY_1)

    assert summary.sweep_skipped
    assert not summary.alias_moved
    assert alias_target(client) is None
    assert len(stored(client)) == 5


def test_empty_fetch_never_sweeps(client: QdrantClient) -> None:
    run(client, FakeCtGov(recorded_studies()), at=DAY_1)

    summary = run(client, FakeCtGov([], total_count=0), at=DAY_2)

    assert summary.sweep_skipped
    assert len(stored(client)) == 5


def test_trial_on_two_pages_is_counted_and_embedded_once(
    client: QdrantClient,
) -> None:
    studies = recorded_studies()
    shifted = [*studies[:2], studies[1], *studies[2:]]
    encoder = CountingEncoder()

    summary = run(client, FakeCtGov(shifted, total_count=5), at=DAY_1, encoder=encoder)

    assert summary.fetched == 5
    assert (summary.new, summary.updated, summary.unchanged) == (5, 0, 0)
    assert len(encoder.embedded) == 5
    assert not summary.sweep_skipped


def test_rerun_after_a_crash_converges_without_re_embedding(
    client: QdrantClient,
) -> None:
    studies = recorded_studies()
    crashing = CountingEncoder(fail_after=2)

    with pytest.raises(RuntimeError, match="encoder crashed"):
        run(client, FakeCtGov(studies), at=DAY_1, encoder=crashing)

    assert alias_target(client) is None
    assert len(stored(client)) == 2
    encoder = CountingEncoder()

    summary = run(client, FakeCtGov(studies), at=DAY_2, encoder=encoder)

    assert len(encoder.embedded) == 3
    assert (summary.new, summary.unchanged) == (3, 2)
    assert summary.alias_moved
    assert len(stored(client)) == 5
    assert last_seen(client) == {DAY_2}


def test_spec_change_builds_a_new_collection_and_keeps_the_old_one(
    client: QdrantClient,
) -> None:
    studies = recorded_studies()
    run(client, FakeCtGov(studies), at=DAY_1)
    old_points = stored(client)
    new_spec = CURRENT_SPEC.model_copy(update={"text_recipe_version": 2})
    encoder = CountingEncoder()

    summary = run(client, FakeCtGov(studies), at=DAY_2, encoder=encoder, spec=new_spec)

    assert summary.collection == collection_name(new_spec) != COLLECTION
    assert summary.new == 5
    assert len(encoder.embedded) == 5
    assert summary.alias_moved
    assert alias_target(client) == collection_name(new_spec)
    assert stored(client, COLLECTION) == old_points
    assert len(stored(client, collection_name(new_spec))) == 5


def test_a_real_collection_named_trials_stops_the_run_before_any_work(
    client: QdrantClient,
) -> None:
    client.create_collection(ALIAS, vectors_config={})
    ctgov = FakeCtGov(recorded_studies())
    encoder = CountingEncoder()

    with pytest.raises(AliasBlockedError):
        run(client, ctgov, at=DAY_1, encoder=encoder)

    assert ctgov.requests == 0
    assert encoder.embedded == []
    assert client.collection_exists(ALIAS)
    assert not client.collection_exists(COLLECTION)


def test_a_qdrant_5xx_is_retried(
    client: QdrantClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_upsert = client.upsert
    failures = [UnexpectedResponse(503, "", b"{}", httpx.Headers())]

    def flaky_upsert(*args: Any, **kwargs: Any) -> qm.UpdateResult:
        if failures:
            raise failures.pop()
        return real_upsert(*args, **kwargs)

    monkeypatch.setattr(client, "upsert", flaky_upsert)
    sleeps: list[float] = []

    summary = run(client, FakeCtGov(recorded_studies()), at=DAY_1, sleeps=sleeps)

    assert len(sleeps) == 1
    assert summary.new == 5
    assert len(stored(client)) == 5
