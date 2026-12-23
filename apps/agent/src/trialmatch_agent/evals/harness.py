"""Run TREC topics through the real matching pipeline and score the run."""

import asyncio
import datetime
import logging
import math
import tempfile
import time
import uuid
from collections.abc import Sequence
from pathlib import Path

import httpx2
from anthropic import AsyncAnthropic
from pydantic import BaseModel, ConfigDict
from qdrant_client import QdrantClient

from trialmatch_agent import eligibility_criteria, note
from trialmatch_agent.config import ScoreWeights
from trialmatch_agent.encoders.bm25 import pinned_bm25
from trialmatch_agent.encoders.embedding_spec import CURRENT_SPEC
from trialmatch_agent.encoders.protocols import DenseEncoder, Reranker
from trialmatch_agent.evals.claude_cache import CachingTransport, ClaudeCall
from trialmatch_agent.evals.index import QDRANT_DIR, TREC_DIR, serve_eval_index
from trialmatch_agent.evals.metrics import (
    FinalTrial,
    Metrics,
    TopicResult,
    compute_metrics,
)
from trialmatch_agent.evals.pricing import cost_usd
from trialmatch_agent.evals.trec.files import make_download_client
from trialmatch_agent.evals.trec.topics import Topic, Track, load_track
from trialmatch_agent.match import Pipeline, run_pipeline
from trialmatch_agent.models import Usage
from trialmatch_agent.qdrant.collection import collection_name
from trialmatch_agent.rerank import TOP_TRIALS
from trialmatch_agent.retrieve import CANDIDATES
from trialmatch_agent.score import is_disqualified

logger = logging.getLogger(__name__)

# Subfolder of the eval directory (the Modal Volume) for cached Claude replies.
CLAUDE_CACHE_DIR = "claude-cache"
# Each topic sends up to about 20 Claude requests at once, so a run can pass
# the organization's concurrent-request limit; the SDK backs off on each 429,
# which is not billed, and two retries were not enough at 4 topics at a time.
_MAX_RETRIES = 6


class EvalConfig(BaseModel):
    """What one run measured: the topics and every setting that shapes a result."""

    model_config = ConfigDict(frozen=True)

    year: int
    topics: list[int]
    models: dict[str, str]
    candidates: int
    top_trials: int
    collection: str
    refresh: bool
    concurrency: int


class Cost(BaseModel):
    """What the run's Claude calls cost at list price, without and with the cache."""

    model_config = ConfigDict(frozen=True)

    list_usd: float
    # Cache misses only: what this run actually paid.
    billed_usd: float
    tokens: dict[str, Usage]
    cache_hits: int
    cache_misses: int


class StageTimings(BaseModel):
    """Nearest-rank percentiles of one stage's duration over the topics."""

    model_config = ConfigDict(frozen=True)

    p50_ms: float
    p95_ms: float


class EvalRun(BaseModel):
    """One eval run: its config, metrics, cost, timings and per-topic results."""

    model_config = ConfigDict(frozen=True)

    run_id: str
    started_at: datetime.datetime
    git_sha: str | None
    config: EvalConfig
    metrics: Metrics
    cost: Cost
    wall_ms: float
    stage_ms: dict[str, StageTimings]
    failures: list[int]
    topics: list[TopicResult]


async def run_eval(
    track: Track,
    topic_count: int,
    pipeline: Pipeline,
    calls: Sequence[ClaudeCall],
    *,
    git_sha: str | None,
    refresh: bool,
    concurrency: int = 2,
) -> EvalRun:
    """Run the track's first topic_count topics, concurrency at a time, and score them.

    calls is the list the pipeline's Claude transport records into; it is
    read once every topic has finished. A topic that raises is recorded as a
    failure and the rest still run.
    """
    if topic_count < 1:
        raise ValueError(f"topic_count must be at least 1, not {topic_count}")
    topics = sorted(track.topics, key=lambda t: t.number)[:topic_count]
    started_at = datetime.datetime.now(datetime.UTC)
    started = time.perf_counter()
    semaphore = asyncio.Semaphore(concurrency)
    results = await asyncio.gather(
        *(_run_topic(topic, pipeline, semaphore) for topic in topics)
    )
    wall_ms = round((time.perf_counter() - started) * 1000, 1)

    return EvalRun(
        run_id=f"trec{track.year}-{started_at:%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:6]}",
        started_at=started_at,
        git_sha=git_sha,
        config=EvalConfig(
            year=track.year,
            topics=[topic.number for topic in topics],
            models={
                "parse_note": note.MODEL,
                "check_trials": eligibility_criteria.MODEL,
                "check_trials_retry": eligibility_criteria.RETRY_MODEL,
            },
            candidates=CANDIDATES,
            top_trials=TOP_TRIALS,
            collection=collection_name(CURRENT_SPEC),
            refresh=refresh,
            concurrency=concurrency,
        ),
        metrics=compute_metrics(results, track.judgments),
        cost=_cost(calls),
        wall_ms=wall_ms,
        stage_ms=_stage_timings(results),
        failures=[r.topic for r in results if r.error is not None],
        topics=results,
    )


def run_trec_eval(
    eval_dir: Path,
    *,
    binary: Path,
    dense: DenseEncoder,
    reranker: Reranker,
    year: int,
    topic_count: int,
    refresh: bool,
    concurrency: int,
    git_sha: str | None,
) -> EvalRun:
    """Restore the eval index and run the eval, caching Claude under eval_dir.

    AsyncAnthropic reads ANTHROPIC_API_KEY from the environment.
    """
    with make_download_client() as client:
        track = load_track(year, eval_dir / TREC_DIR, client)
    sparse = pinned_bm25()
    transport = CachingTransport(
        httpx2.AsyncHTTPTransport(), eval_dir / CLAUDE_CACHE_DIR, refresh=refresh
    )

    async def run(qdrant: QdrantClient) -> EvalRun:
        async with httpx2.AsyncClient(transport=transport) as http:
            pipeline = Pipeline(
                claude=AsyncAnthropic(http_client=http, max_retries=_MAX_RETRIES),
                qdrant=qdrant,
                dense=dense,
                sparse=sparse,
                reranker=reranker,
                weights=ScoreWeights(),
            )
            return await run_eval(
                track,
                topic_count,
                pipeline,
                transport.calls,
                git_sha=git_sha,
                refresh=refresh,
                concurrency=concurrency,
            )

    with (
        tempfile.TemporaryDirectory() as workdir,
        serve_eval_index(binary, eval_dir / QDRANT_DIR, Path(workdir)) as qdrant,
    ):
        return asyncio.run(run(qdrant))


def summary(run: EvalRun) -> str:
    """The run's metrics, cost and timings as a short plain-text report."""
    m = run.metrics
    config = run.config
    lines = [
        f"run {run.run_id}  git {run.git_sha or 'unknown'}",
        f"TREC {config.year}: {len(config.topics)} topics "
        f"({config.topics[0]}-{config.topics[-1]}), {m.topics} scored, "
        f"{len(run.failures)} failed",
        "",
        f"{'':<16}{'recall@50':>10}{'ndcg@10':>10}{'p@10':>10}{'mrr':>10}",
    ]
    for label, scores in (
        (f"retrieval ({config.candidates})", m.retrieval),
        (f"rerank ({config.top_trials})", m.rerank),
        ("final (score)", m.final),
    ):
        row = "".join(
            f"{_number(scores.get(name)):>10}"
            for name in ("recall@50", "ndcg@10", "p@10", "mrr")
        )
        lines.append(f"{label:<16}{row}")
    c = m.checker
    lines += [
        "",
        f"judged@10 {_number(m.judged_at_10)}  excluded@10 {_number(m.excluded_at_10)}",
        f"checker (ELIGIBLE positive): accuracy {_number(c.accuracy)}  "
        f"precision {_number(c.precision)}  recall {_number(c.recall)}  "
        f"F1 {_number(c.f1)}  (tp {c.true_positives} fp {c.false_positives} "
        f"tn {c.true_negatives} fn {c.false_negatives})",
        "",
        f"claude: list ${run.cost.list_usd:.4f}  billed ${run.cost.billed_usd:.4f}  "
        f"cache {run.cost.cache_hits} hits / {run.cost.cache_misses} misses",
    ]
    lines += [
        f"  {model}: input {u.input_tokens:,}  output {u.output_tokens:,}  "
        f"cache read {u.cache_read_input_tokens:,}  "
        f"cache write {u.cache_creation_input_tokens:,}"
        for model, u in sorted(run.cost.tokens.items())
    ]
    lines += ["", f"wall {run.wall_ms / 1000:.1f} s; per topic p50 / p95:"]
    lines += [
        f"  {stage:<14}{t.p50_ms / 1000:>7.1f} s {t.p95_ms / 1000:>7.1f} s"
        for stage, t in run.stage_ms.items()
    ]
    lines += [
        f"failed topic {r.topic}: {r.error}" for r in run.topics if r.error is not None
    ]
    return "\n".join(lines)


async def _run_topic(
    topic: Topic, pipeline: Pipeline, semaphore: asyncio.Semaphore
) -> TopicResult:
    async with semaphore:
        try:
            trace = await run_pipeline(topic.note, pipeline)
        # The run's job is to report every topic, so one failure must not
        # cancel the others; the error is kept in the result.
        except Exception as error:
            logger.warning("topic %d failed: %r", topic.number, error)
            return TopicResult(
                topic=topic.number, error=f"{type(error).__name__}: {error}"
            )
    logger.info("topic %d done in %.0f ms", topic.number, trace.timings_ms["total"])
    return TopicResult(
        topic=topic.number,
        retrieved=[t.nct_id for t in trace.retrieved],
        reranked=[t.nct_id for t in trace.reranked],
        final=[
            FinalTrial(
                nct_id=m.trial.nct_id,
                score=m.score,
                predicted_eligible=not is_disqualified(m.criteria, m.verdicts),
            )
            for m in trace.matches
        ],
        timings_ms=trace.timings_ms,
    )


def _cost(calls: Sequence[ClaudeCall]) -> Cost:
    tokens: dict[str, Usage] = {}
    for call in calls:
        tokens[call.model] = tokens.get(call.model, Usage()) + call.usage
    return Cost(
        list_usd=sum(cost_usd(c.model, c.usage) for c in calls),
        billed_usd=sum(cost_usd(c.model, c.usage) for c in calls if not c.cache_hit),
        tokens=tokens,
        cache_hits=sum(c.cache_hit for c in calls),
        cache_misses=sum(not c.cache_hit for c in calls),
    )


def _stage_timings(results: Sequence[TopicResult]) -> dict[str, StageTimings]:
    by_stage: dict[str, list[float]] = {}
    for result in results:
        if result.error is None:
            for stage, ms in result.timings_ms.items():
                by_stage.setdefault(stage, []).append(ms)
    return {
        stage: StageTimings(p50_ms=_percentile(ms, 50), p95_ms=_percentile(ms, 95))
        for stage, ms in by_stage.items()
    }


def _percentile(values: Sequence[float], percent: int) -> float:
    ordered = sorted(values)
    return ordered[max(math.ceil(percent / 100 * len(ordered)), 1) - 1]


def _number(value: float | None) -> str:
    return "-" if value is None else f"{value:.3f}"
