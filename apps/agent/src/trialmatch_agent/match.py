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
from qdrant_client import QdrantClient

from trialmatch_agent.config import ScoreWeights
from trialmatch_agent.eligibility_criteria import check_trials
from trialmatch_agent.encoders.protocols import DenseEncoder, Reranker, SparseEncoder
from trialmatch_agent.models import MatchResponse, TrialMatch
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


async def match(note: str, pipeline: Pipeline) -> MatchResponse:
    """Trials the patient in note may qualify for, best score first."""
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
    usage = sum((check.usage for check in checks), parsed.usage)
    response = MatchResponse(
        run_id=uuid.uuid4(), trials=matches, timings_ms=timings, usage=usage
    )
    logger.info(
        json.dumps(
            {
                "step": "match",
                "run_id": str(response.run_id),
                "trials": len(matches),
                "timings_ms": timings,
                "usage": usage.model_dump(),
            }
        )
    )
    return response


@contextmanager
def _timed(timings: dict[str, float], step: str) -> Iterator[None]:
    started = time.perf_counter()
    yield
    timings[step] = round((time.perf_counter() - started) * 1000, 1)
