import asyncio
import datetime
import json
import logging
import re
from collections.abc import Callable, Iterator, Sequence
from typing import Any

import httpx2
import pytest
from anthropic import AsyncAnthropic
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from qdrant_client import models as qm
from test_eligibility_criteria import LIVE_NOTE, sse, verdict
from test_eligibility_criteria import NOTE as CHECKED_NOTE
from test_eligibility_criteria import trial as checked_trial
from test_note import PROFILE
from test_note import reply as parse_reply
from test_retrieve import SEEN, index, point

from trialmatch_agent.api import app, get_encoders, get_pipeline
from trialmatch_agent.config import ScoreWeights, Settings, get_settings
from trialmatch_agent.encoders.embedding_spec import CURRENT_SPEC
from trialmatch_agent.encoders.trial_text import TrialText
from trialmatch_agent.match import Pipeline, match, run_pipeline
from trialmatch_agent.models import (
    CriterionType,
    MatchResponse,
    Trial,
    TrialMatch,
    Usage,
    Verdict,
)
from trialmatch_agent.qdrant.collection import ensure_collection, point_alias

TOKEN = "test-agent-token"
CHECK_USAGE = Usage(input_tokens=500, output_tokens=200, cache_read_input_tokens=300)
PARSE_USAGE = Usage(input_tokens=420, output_tokens=180)

# Each trial requires metastatic breast cancer [0] and HER2-negative disease
# [1], and excludes pregnancy [2]. The note is a HER2-positive patient.
FAILS_HER2 = checked_trial(1)
UNSURE = checked_trial(2)
QUALIFIES = checked_trial(3)
TRIALS = [FAILS_HER2, UNSURE, QUALIFIES]
VERDICTS = {
    FAILS_HER2.nct_id: [
        verdict(0, "met", [0], "metastatic breast cancer"),
        verdict(1, "not_met", [1], "HER2-positive disease"),
        verdict(2, "not_met", [0], "postmenopausal woman"),
    ],
    UNSURE.nct_id: [
        verdict(0, "met", [0], "metastatic breast cancer"),
        verdict(1, "unknown"),
        verdict(2, "unknown"),
    ],
    QUALIFIES.nct_id: [
        verdict(0, "met", [0], "metastatic breast cancer"),
        verdict(1, "met", [1], "HER2-positive disease"),
        verdict(2, "not_met", [0], "postmenopausal woman"),
    ],
}
# The reranker puts the trial that fails HER2 first, so only scoring can
# move it to the bottom.
RERANK_SCORES = {FAILS_HER2.nct_id: 3.0, UNSURE.nct_id: 2.0, QUALIFIES.nct_id: 1.0}


class FakeClaude:
    """Answers parse_note with a profile and each trial check with verdicts."""

    def __init__(self, delay: float, parse_stop_reason: str) -> None:
        self.delay = delay
        self.parse_stop_reason = parse_stop_reason
        self.bodies: list[dict[str, Any]] = []
        self.client = AsyncAnthropic(
            api_key="test-key",
            max_retries=0,
            http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(self.handle)),
        )

    async def handle(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.bodies.append(body)
        await asyncio.sleep(self.delay)
        if not body.get("stream"):
            text = json.dumps(PROFILE) if self.parse_stop_reason == "end_turn" else None
            return httpx2.Response(200, json=parse_reply(self.parse_stop_reason, text))
        nct_id = re.findall(r"NCT\d{8}", body["messages"][0]["content"][1]["text"])[0]
        return httpx2.Response(
            200,
            text=sse("end_turn", VERDICTS[nct_id], usage=CHECK_USAGE),
            headers={"content-type": "text/event-stream"},
        )


class DenseFake:
    def embed_trials(self, texts: Sequence[Any]) -> list[list[float]]:
        raise AssertionError("matching never embeds trials")

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        return [[1.0] + [0.0] * 767 for _ in queries]


class SparseFake:
    def embed_trials(self, texts: Sequence[Any]) -> list[qm.SparseVector]:
        raise AssertionError("matching never embeds trials")

    def embed_queries(self, queries: Sequence[str]) -> list[qm.SparseVector]:
        return [qm.SparseVector(indices=[0], values=[1.0]) for _ in queries]


class RerankerFake:
    def __init__(self, trials: Sequence[Trial]) -> None:
        self._scores = {
            TrialText.from_trial(t).as_text(): RERANK_SCORES[t.nct_id] for t in trials
        }

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        return [self._scores[d] for d in documents]


def settings(timeout_seconds: float = 30.0) -> Settings:
    return Settings(
        _env_file=None,
        anthropic_api_key="test-key",
        qdrant_url="http://localhost:6333",
        agent_token=TOKEN,
        match_timeout_seconds=timeout_seconds,
    )


def fake_pipeline(qdrant: QdrantClient, claude: AsyncAnthropic) -> Pipeline:
    """A pipeline on fake encoders that rerank TRIALS in RERANK_SCORES order."""
    return Pipeline(
        claude=claude,
        qdrant=qdrant,
        dense=DenseFake(),
        sparse=SparseFake(),
        reranker=RerankerFake(TRIALS),
        weights=ScoreWeights(),
    )


Serve = Callable[..., tuple[TestClient, FakeClaude]]


@pytest.fixture
def serve(client: QdrantClient) -> Iterator[Serve]:
    """A TestClient whose pipeline fakes Claude, the encoders and Qdrant."""
    index(client, [point(t) for t in TRIALS])

    def start(
        timeout_seconds: float = 30.0,
        delay: float = 0.0,
        parse_stop_reason: str = "end_turn",
    ) -> tuple[TestClient, FakeClaude]:
        claude = FakeClaude(delay, parse_stop_reason)
        app.dependency_overrides[get_settings] = lambda: settings(timeout_seconds)
        app.dependency_overrides[get_pipeline] = lambda: fake_pipeline(
            client, claude.client
        )
        return TestClient(app), claude

    yield start
    app.dependency_overrides.clear()


def post(client: TestClient, note: str, token: str | None = TOKEN) -> httpx2.Response:
    headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    return client.post("/match", json={"note": note}, headers=headers)


def index_status(client: QdrantClient, token: str | None = TOKEN) -> httpx2.Response:
    app.dependency_overrides[get_settings] = settings
    app.dependency_overrides[get_pipeline] = lambda: fake_pipeline(
        client, FakeClaude(0.0, "end_turn").client
    )
    headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    try:
        return TestClient(app).get("/index-status", headers=headers)
    finally:
        app.dependency_overrides.clear()


def test_index_status_is_the_newest_time_the_sync_saw_a_trial(
    client: QdrantClient,
) -> None:
    later = point(QUALIFIES)
    assert later.payload is not None
    later.payload["last_seen_at"] = (SEEN + datetime.timedelta(days=1)).isoformat()
    index(client, [point(FAILS_HER2), later, point(UNSURE)])

    response = index_status(client)

    assert response.status_code == 200
    assert response.json() == {"refreshed_at": "2026-12-05T06:00:00Z"}


def test_index_status_of_an_empty_index_is_null(client: QdrantClient) -> None:
    point_alias(client, ensure_collection(client, CURRENT_SPEC).collection)

    assert index_status(client).json() == {"refreshed_at": None}


def test_index_status_needs_the_agent_token(client: QdrantClient) -> None:
    assert index_status(client, token=None).status_code == 401


class WarmFake:
    def __init__(self) -> None:
        self.warmed = 0

    async def warm(self) -> None:
        self.warmed += 1


def warm(token: str | None = TOKEN) -> tuple[httpx2.Response, WarmFake]:
    encoders = WarmFake()
    app.dependency_overrides[get_settings] = settings
    app.dependency_overrides[get_encoders] = lambda: encoders
    headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    try:
        return TestClient(app).post("/warm", headers=headers), encoders
    finally:
        app.dependency_overrides.clear()


def test_warm_starts_the_gpu_once_and_accepts() -> None:
    response, encoders = warm()

    assert response.status_code == 202
    assert response.content == b""
    assert encoders.warmed == 1


def test_warm_needs_the_agent_token() -> None:
    response, encoders = warm(token=None)

    assert response.status_code == 401
    assert encoders.warmed == 0


@pytest.mark.parametrize(
    "token", [None, "wrong-token", ""], ids=["missing", "wrong", "empty"]
)
def test_rejects_a_request_without_the_agent_token(token: str | None) -> None:
    def no_pipeline() -> Pipeline:
        raise AssertionError("the pipeline must not be built for a rejected call")

    app.dependency_overrides[get_settings] = settings
    app.dependency_overrides[get_pipeline] = no_pipeline
    try:
        response = post(TestClient(app), CHECKED_NOTE, token=token)
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_ranks_the_checked_trials_by_score(serve: Serve) -> None:
    client, claude = serve()

    response = post(client, CHECKED_NOTE)

    assert response.status_code == 200
    result = MatchResponse.model_validate(response.json())
    assert [m.trial.nct_id for m in result.trials] == [
        QUALIFIES.nct_id,
        UNSURE.nct_id,
        FAILS_HER2.nct_id,
    ]
    assert [m.score for m in result.trials] == pytest.approx(
        [1.0, 0.5 - 0.02, 0.5 - 10.0]
    )
    assert len(claude.bodies) == 1 + len(TRIALS)


def test_reports_who_the_note_describes(serve: Serve) -> None:
    client, _ = serve()

    response = post(client, CHECKED_NOTE)

    assert response.json()["patient"] == {
        "age_months": 58 * 12,
        "sex": "FEMALE",
        "conditions": PROFILE["conditions"],
    }


def test_reports_the_run_id_timings_and_summed_usage(serve: Serve) -> None:
    client, _ = serve()

    result = MatchResponse.model_validate(post(client, CHECKED_NOTE).json())

    assert result.run_id.version == 4
    assert set(result.timings_ms) == {
        "parse_note",
        "retrieve",
        "rerank",
        "check_trials",
        "total",
    }
    assert result.timings_ms["total"] >= result.timings_ms["check_trials"]
    checks = Usage()
    for _ in TRIALS:
        checks += CHECK_USAGE
    assert result.usage == PARSE_USAGE + checks


def test_logs_one_match_line_and_never_the_note(
    serve: Serve, caplog: pytest.LogCaptureFixture
) -> None:
    client, _ = serve()
    caplog.set_level(logging.INFO, logger="trialmatch_agent")

    result = post(client, CHECKED_NOTE).json()

    lines = [json.loads(r.getMessage()) for r in caplog.records]
    [logged] = [line for line in lines if line["step"] == "match"]
    assert logged["run_id"] == result["run_id"]
    assert logged["trials"] == len(TRIALS)
    assert logged["usage"] == result["usage"]
    assert "HER2-positive" not in caplog.text
    assert "postmenopausal" not in caplog.text


def test_the_trace_shows_each_stage_and_match_returns_its_ranking(
    client: QdrantClient,
) -> None:
    index(client, [point(t) for t in TRIALS])
    pipeline = fake_pipeline(client, FakeClaude(0.0, "end_turn").client)

    trace = asyncio.run(run_pipeline(CHECKED_NOTE, pipeline))
    response = asyncio.run(match(CHECKED_NOTE, pipeline))

    assert {t.nct_id for t in trace.retrieved} == {t.nct_id for t in TRIALS}
    assert [t.nct_id for t in trace.reranked] == [
        FAILS_HER2.nct_id,
        UNSURE.nct_id,
        QUALIFIES.nct_id,
    ]
    assert [m.trial.nct_id for m in trace.matches] == [
        m.trial.nct_id for m in response.trials
    ]
    assert trace.matches[0].trial.nct_id == QUALIFIES.nct_id


def test_a_match_slower_than_the_timeout_is_a_504(serve: Serve) -> None:
    client, _ = serve(timeout_seconds=0.05, delay=5.0)

    response = post(client, CHECKED_NOTE)

    assert response.status_code == 504


@pytest.mark.parametrize(
    "note",
    [" \n ", "secret patient text " * 2_000],
    ids=["empty", "oversized"],
)
def test_a_note_parse_note_rejects_is_a_422_that_does_not_echo_it(
    serve: Serve, note: str
) -> None:
    client, claude = serve()

    response = post(client, note)

    assert response.status_code == 422
    assert "secret patient text" not in response.text
    assert claude.bodies == []


def test_a_note_claude_will_not_parse_is_a_502(serve: Serve) -> None:
    client, _ = serve(parse_stop_reason="refusal")

    response = post(client, CHECKED_NOTE)

    assert response.status_code == 502


@pytest.mark.live
def test_live_match_ranks_her2_negative_trials_last() -> None:
    token = get_settings().agent_token.get_secret_value()

    response = post(TestClient(app), LIVE_NOTE, token=token)

    assert response.status_code == 200, response.text
    result = MatchResponse.model_validate(response.json())
    print(f"\ntimings_ms {result.timings_ms}\nusage {result.usage}")
    for m in result.trials:
        counts = {v: sum(x.verdict is v for x in m.verdicts) for v in Verdict}
        print(f"{m.score:8.3f} {m.trial.nct_id} {dict(counts)} {m.trial.title}")

    assert 1 <= len(result.trials) <= 10
    scores = [m.score for m in result.trials]
    assert scores == sorted(scores, reverse=True)

    def fails_an_inclusion(m: TrialMatch) -> bool:
        return any(
            c.type is CriterionType.INCLUSION and v.verdict is Verdict.NOT_MET
            for c, v in zip(m.criteria, m.verdicts, strict=True)
        )

    failed = [m.score for m in result.trials if fails_an_inclusion(m)]
    passed = [m.score for m in result.trials if not fails_an_inclusion(m)]
    assert not failed or not passed or max(failed) < min(passed)
    assert result.timings_ms["total"] < 60_000
