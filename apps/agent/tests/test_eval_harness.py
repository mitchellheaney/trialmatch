import asyncio
from pathlib import Path

import httpx2
import pytest
from anthropic import AsyncAnthropic
from qdrant_client import QdrantClient
from test_api import (
    CHECK_USAGE,
    FAILS_HER2,
    PARSE_USAGE,
    QUALIFIES,
    TRIALS,
    UNSURE,
    FakeClaude,
    fake_pipeline,
)
from test_eligibility_criteria import NOTE
from test_retrieve import index, point

from trialmatch_agent.evals.claude_cache import CachingTransport
from trialmatch_agent.evals.harness import EvalRun, run_eval, summary
from trialmatch_agent.evals.pricing import cost_usd
from trialmatch_agent.evals.trec.topics import Grade, Judgment, Topic, Track

# Over parse_note's limit, so the topic fails before any Claude call.
OVERSIZED_NOTE = "A long note. " * 2_000

TRACK = Track(
    year=2021,
    topics=[
        Topic(year=2021, number=3, note=NOTE),
        Topic(year=2021, number=2, note=NOTE),
        Topic(year=2021, number=1, note=OVERSIZED_NOTE),
    ],
    judgments=[
        Judgment(topic=2, nct_id=QUALIFIES.nct_id, grade=Grade.ELIGIBLE),
        Judgment(topic=2, nct_id=FAILS_HER2.nct_id, grade=Grade.EXCLUDED),
    ],
)


def evaluate(client: QdrantClient, cache_dir: Path) -> EvalRun:
    index(client, [point(t) for t in TRIALS])
    transport = CachingTransport(
        httpx2.MockTransport(FakeClaude(0.0, "end_turn").handle),
        cache_dir,
        refresh=False,
    )
    claude = AsyncAnthropic(
        api_key="test-key",
        max_retries=0,
        http_client=httpx2.AsyncClient(transport=transport),
    )
    return asyncio.run(
        run_eval(
            TRACK,
            2,
            fake_pipeline(client, claude),
            transport.calls,
            git_sha="abc1234",
            refresh=False,
        )
    )


def test_records_a_failed_topic_and_scores_the_rest(
    client: QdrantClient, tmp_path: Path
) -> None:
    run = evaluate(client, tmp_path)

    assert run.config.topics == [1, 2]
    assert run.failures == [1]
    failed, scored = run.topics
    assert failed.error is not None and "InvalidNoteError" in failed.error
    assert [t.nct_id for t in scored.final] == [
        QUALIFIES.nct_id,
        UNSURE.nct_id,
        FAILS_HER2.nct_id,
    ]
    assert [t.predicted_eligible for t in scored.final] == [True, True, False]
    assert run.metrics.topics == 1
    assert run.metrics.final["mrr"] == pytest.approx(1.0)
    checker = run.metrics.checker
    assert (checker.true_positives, checker.true_negatives) == (1, 1)
    assert set(run.stage_ms) == {
        "parse_note",
        "retrieve",
        "rerank",
        "check_trials",
        "total",
    }


def test_prices_every_claude_call_of_the_run(
    client: QdrantClient, tmp_path: Path
) -> None:
    run = evaluate(client, tmp_path)

    expected = cost_usd("claude-opus-5-5", PARSE_USAGE) + len(TRIALS) * cost_usd(
        "claude-haiku-5-5", CHECK_USAGE
    )
    assert run.cost.list_usd == pytest.approx(expected)
    assert run.cost.billed_usd == pytest.approx(expected)
    assert (run.cost.cache_hits, run.cost.cache_misses) == (0, 1 + len(TRIALS))
    assert run.cost.tokens["claude-opus-5-5"] == PARSE_USAGE


def test_a_rerun_replays_every_reply_and_bills_nothing(
    client: QdrantClient, tmp_path: Path
) -> None:
    first = evaluate(client, tmp_path)
    second = evaluate(client, tmp_path)

    assert second.cost.billed_usd == 0.0
    assert second.cost.list_usd == pytest.approx(first.cost.list_usd)
    assert second.topics[1].final == first.topics[1].final


def test_the_summary_shows_the_scores_cost_and_failures(
    client: QdrantClient, tmp_path: Path
) -> None:
    text = summary(evaluate(client, tmp_path))

    assert "TREC 2021: 2 topics (1-2), 1 scored, 1 failed" in text
    assert "billed $" in text
    assert "failed topic 1: InvalidNoteError" in text
