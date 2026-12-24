"""The whole matching pipeline: parse the note, find, rerank, check and score trials."""

import asyncio
import json
import logging
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from anthropic import AsyncAnthropic
from pydantic import BaseModel, ConfigDict
from qdrant_client import QdrantClient

from trialmatch_agent.config import ScoreWeights
from trialmatch_agent.eligibility_criteria import check_trials
from trialmatch_agent.encoders.protocols import DenseEncoder, Reranker, SparseEncoder
from trialmatch_agent.models import (
    MatchResponse,
    PatientProfile,
    PatientSummary,
    Trial,
    TrialMatch,
    Usage,
)
from trialmatch_agent.note import parse_note
from trialmatch_agent.rerank import rerank
from trialmatch_agent.retrieve import retrieve
from trialmatch_agent.score import score

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Pipeline:
    """The clients, encoders and weights one match run uses."""

    claude: AsyncAnthropic
    qdrant: QdrantClient
    dense: DenseEncoder
    sparse: SparseEncoder
    reranker: Reranker
    weights: ScoreWeights


class PipelineTrace(BaseModel):
    """Every stage's output for one note, so evals can score each stage."""

    model_config = ConfigDict(frozen=True)

    profile: PatientProfile
    # Best first, in RRF order.
    retrieved: list[Trial]
    # Best first, by the cross-encoder.
    reranked: list[Trial]
    # Best score first: the final ranking /match returns.
    matches: list[TrialMatch]
    usage: Usage
    timings_ms: dict[str, float]


async def run_pipeline(note: str, pipeline: Pipeline) -> PipelineTrace:
    """Parse the note, then retrieve, rerank, check and score trials for it."""
    timings: dict[str, float] = {}
    with _timed(timings, "total"):
        with _timed(timings, "parse_note"):
            parsed = await parse_note(note, pipeline.claude)
        # retrieve and rerank block on network calls, so they run off the loop.
        with _timed(timings, "retrieve"):
            candidates = await asyncio.to_thread(
                retrieve,
                pipeline.qdrant,
                parsed.profile,
                dense=pipeline.dense,
                sparse=pipeline.sparse,
            )
        with _timed(timings, "rerank"):
            top = await asyncio.to_thread(
                rerank, pipeline.reranker, parsed.profile, candidates
            )
        with _timed(timings, "check_trials"):
            checks = await check_trials(note, top, pipeline.claude)

    matches = [
        TrialMatch(
            trial=check.trial,
            score=score(check.criteria, check.verdicts, pipeline.weights),
            criteria=check.criteria,
            verdicts=check.verdicts,
        )
        for check in checks
    ]
    # sorted stays stable with reverse=True, so ties keep their rerank order.
    matches.sort(key=lambda m: m.score, reverse=True)
    return PipelineTrace(
        profile=parsed.profile,
        retrieved=candidates,
        reranked=top,
        matches=matches,
        usage=sum((check.usage for check in checks), parsed.usage),
        timings_ms=timings,
    )


async def match(note: str, pipeline: Pipeline) -> MatchResponse:
    """Trials the patient in note may qualify for, best score first."""
    trace = await run_pipeline(note, pipeline)
    response = MatchResponse(
        run_id=uuid.uuid4(),
        patient=PatientSummary(
            age_months=trace.profile.age_months,
            sex=trace.profile.sex,
            conditions=trace.profile.conditions,
        ),
        trials=trace.matches,
        timings_ms=trace.timings_ms,
        usage=trace.usage,
    )
    logger.info(
        json.dumps(
            {
                "step": "match",
                "run_id": str(response.run_id),
                "trials": len(response.trials),
                "timings_ms": response.timings_ms,
                "usage": response.usage.model_dump(),
            }
        )
    )
    return response


@contextmanager
def _timed(timings: dict[str, float], step: str) -> Iterator[None]:
    started = time.perf_counter()
    yield
    timings[step] = round((time.perf_counter() - started) * 1000, 1)
