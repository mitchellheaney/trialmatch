"""Judge each eligibility criterion of the top trials against the patient note."""

import asyncio
import json
import logging
import re
import time
from collections.abc import Callable, Sequence
from typing import Literal

from anthropic import AsyncAnthropic, transform_schema
from anthropic.types import Message, MessageParam
from pydantic import BaseModel, ConfigDict, ValidationError

from trialmatch_agent.criteria_splitter import split_criteria
from trialmatch_agent.models import (
    Criterion,
    CriterionVerdict,
    Trial,
    Usage,
    Verdict,
)

logger = logging.getLogger(__name__)

MODEL = "claude-haiku-5-5"
# Haiku 5.5 has no server-side fallback, so a refusal is retried here.
RETRY_MODEL = "claude-sonnet-5-5"
# A call's duration grows with its criteria and a match waits for its slowest
# call, so a long trial is split into parallel calls of at most this many.
CRITERIA_PER_CALL = 40
# Thinking counts against max_tokens. Low-effort thinking plus about 100
# tokens per verdict fits a chunk of CRITERIA_PER_CALL with room to spare.
_MAX_TOKENS = 16_384
_TIMEOUT_SECONDS = 120.0

_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+|\n+")

_SYSTEM_PROMPT = """\
You screen a patient for a clinical trial. You receive a patient note split \
into numbered sentences and the trial's eligibility criteria, each with its \
index and whether it is an inclusion or an exclusion criterion. The note is \
synthetic or comes from a public benchmark (TREC Clinical Trials, Synthea). It \
is never real patient data.

Give exactly one verdict for every criterion, keyed by its criterion_index.

- met: the note shows the patient satisfies the criterion as written. For an \
exclusion criterion, met means the excluding condition applies to the patient, \
so a met exclusion rules the patient out. Example: for the exclusion "HER2-\
positive disease", a note stating HER2-positive breast cancer is met.
- not_met: the note shows the opposite of what the criterion requires. \
Example: for the inclusion "HER2-negative breast cancer", a note stating \
HER2-positive breast cancer is not_met; for the exclusion "Pregnant or \
breastfeeding", a note stating the patient is postmenopausal is not_met.
- unknown: the note does not address the criterion. Never guess, and never \
infer a verdict from silence: a note that does not mention brain metastases \
says nothing about brain metastases. Criteria about consent, contraception, \
laboratory values or organ function the note does not report are unknown.

A criterion with several parts is met only when the note shows every part, \
and not_met when the note contradicts any part. A criterion that offers \
alternatives ("A or B") is met when the note shows any one of them. A \
criterion that applies only to a group the note shows the patient is not in \
asks nothing of this patient, so it is met for an inclusion and not_met for an \
exclusion. Example: "Male patients must use a condom" is met for a woman; cite \
the sentence that shows she is a woman.

Evidence:
- For met and not_met, set evidence_sentence_ids to the numbers of the \
sentences that show it, and copy evidence_quote verbatim from those sentences: \
the exact words, a short span, with no paraphrase, ellipsis or added words.
- For unknown, leave evidence_sentence_ids empty and evidence_quote null.
- rationale: one short sentence that links the evidence to the criterion, or \
says what the note does not report."""


class TrialCheckError(RuntimeError):
    """Claude gave no usable verdicts: refused twice, ran out, or broke the schema."""

    def __init__(self, message: str, stop_reason: str | None) -> None:
        super().__init__(message)
        self.stop_reason = stop_reason


class TrialCheck(BaseModel):
    """One trial's criteria and the checker's verdict on each, in criterion order."""

    model_config = ConfigDict(frozen=True)

    trial: Trial
    criteria: list[Criterion]
    verdicts: list[CriterionVerdict]
    usage: Usage


class _WireVerdict(BaseModel):
    criterion_index: int
    verdict: Verdict
    evidence_sentence_ids: list[int]
    evidence_quote: str | None
    rationale: str


class _WireReply(BaseModel):
    verdicts: list[_WireVerdict]


_REPLY_SCHEMA = transform_schema(_WireReply)

_EvidenceProblem = Literal["missing_evidence", "bad_sentence_id", "quote_not_found"]


async def check_trials(
    note: str, trials: Sequence[Trial], client: AsyncAnthropic
) -> list[TrialCheck]:
    """Check every trial's criteria against note, CRITERIA_PER_CALL per call."""
    sentences = _split_sentences(note)
    chunks_by_trial = [
        _chunks(split_criteria(trial.eligibility_text)) for trial in trials
    ]
    calls = [
        (trial, number, chunk)
        for trial, chunks in zip(trials, chunks_by_trial, strict=True)
        for number, chunk in enumerate(chunks, start=1)
    ]
    first_started = asyncio.Event()

    async def check(
        trial: Trial, number: int, chunk: list[Criterion], *, first: bool
    ) -> tuple[list[CriterionVerdict], Usage]:
        if first:
            try:
                return await _check_chunk(
                    sentences, trial, number, chunk, client, first_started.set
                )
            finally:
                first_started.set()
        # Parallel requests cannot read each other's cache, and an entry is
        # readable once its response starts streaming, so the rest wait for
        # the first call to start and then read the note it cached.
        await first_started.wait()
        return await _check_chunk(sentences, trial, number, chunk, client, lambda: None)

    try:
        async with asyncio.TaskGroup() as group:
            tasks = [
                group.create_task(check(*call, first=i == 0))
                for i, call in enumerate(calls)
            ]
    except ExceptionGroup as failed:
        # Callers branch on TrialCheckError, not on a group holding it.
        raise failed.exceptions[0] from failed

    # calls lists each trial's chunks in order, so the results regroup in turn.
    results = iter(task.result() for task in tasks)
    checks = []
    for trial, chunks in zip(trials, chunks_by_trial, strict=True):
        verdicts: list[CriterionVerdict] = []
        usage = Usage()
        for _ in chunks:
            chunk_verdicts, chunk_usage = next(results)
            verdicts += chunk_verdicts
            usage += chunk_usage
        criteria = [criterion for chunk in chunks for criterion in chunk]
        checks.append(
            TrialCheck(trial=trial, criteria=criteria, verdicts=verdicts, usage=usage)
        )
    return checks


def _chunks(criteria: list[Criterion]) -> list[list[Criterion]]:
    return [
        criteria[start : start + CRITERIA_PER_CALL]
        for start in range(0, len(criteria), CRITERIA_PER_CALL)
    ]


async def _check_chunk(
    sentences: Sequence[str],
    trial: Trial,
    number: int,
    chunk: list[Criterion],
    client: AsyncAnthropic,
    on_started: Callable[[], None],
) -> tuple[list[CriterionVerdict], Usage]:
    messages = _messages(sentences, trial, chunk)
    response = await _stream(client, MODEL, messages, trial.nct_id, number, on_started)
    usage = Usage.from_api(response.usage)
    reply = None if response.stop_reason == "refusal" else _reply(trial, response)
    # Haiku now and then ends a reply early with most criteria missing, which
    # would read as a trial the patient meets nothing of.
    if reply is None or not _covers(reply, chunk):
        response = await _stream(
            client, RETRY_MODEL, messages, trial.nct_id, number, on_started
        )
        usage += Usage.from_api(response.usage)
        reply = _reply(trial, response)
    return _align_verdicts(trial.nct_id, number, chunk, sentences, reply), usage


def _reply(trial: Trial, response: Message) -> _WireReply:
    if response.stop_reason != "end_turn":
        raise TrialCheckError(
            f"Claude stopped with {response.stop_reason!r} before finishing the "
            f"verdicts for {trial.nct_id}",
            response.stop_reason,
        )
    text = "".join(block.text for block in response.content if block.type == "text")
    try:
        return _WireReply.model_validate_json(text)
    except ValidationError as error:
        raise TrialCheckError(
            f"Claude's verdicts for {trial.nct_id} do not match the schema",
            response.stop_reason,
        ) from error


def _covers(reply: _WireReply, criteria: Sequence[Criterion]) -> bool:
    answered = {verdict.criterion_index for verdict in reply.verdicts}
    return all(criterion.index in answered for criterion in criteria)


def _split_sentences(note: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_BREAK.split(note) if s.strip()]


def _messages(
    sentences: Sequence[str], trial: Trial, criteria: Sequence[Criterion]
) -> list[MessageParam]:
    note_block = "\n".join(f"[{i}] {s}" for i, s in enumerate(sentences))
    criteria_block = "\n".join(f"[{c.index}] ({c.type}) {c.text}" for c in criteria)
    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": f"<patient_note>\n{note_block}\n</patient_note>",
                    "cache_control": {"type": "ephemeral"},
                },
                {
                    "type": "text",
                    "text": (
                        f'<trial nct_id="{trial.nct_id}">{trial.title}</trial>\n'
                        f"<criteria>\n{criteria_block}\n</criteria>"
                    ),
                },
            ],
        }
    ]


async def _stream(
    client: AsyncAnthropic,
    model: str,
    messages: list[MessageParam],
    nct_id: str,
    chunk: int,
    on_started: Callable[[], None],
) -> Message:
    started = time.perf_counter()
    async with client.messages.stream(
        model=model,
        max_tokens=_MAX_TOKENS,
        system=_SYSTEM_PROMPT,
        messages=messages,
        # Each criterion is a short reading task, and ten trials run per match.
        output_config={
            "effort": "low",
            "format": {"type": "json_schema", "schema": _REPLY_SCHEMA},
        },
        timeout=_TIMEOUT_SECONDS,
    ) as stream:
        async for _ in stream:
            on_started()
        response = await stream.get_final_message()
    usage = Usage.from_api(response.usage)
    logger.info(
        json.dumps(
            {
                "step": "check_trial",
                "nct_id": nct_id,
                "chunk": chunk,
                "model": response.model,
                "stop_reason": response.stop_reason,
                "duration_ms": round((time.perf_counter() - started) * 1000),
                **usage.model_dump(),
            }
        )
    )
    return response


def _align_verdicts(
    nct_id: str,
    chunk: int,
    criteria: Sequence[Criterion],
    sentences: Sequence[str],
    reply: _WireReply,
) -> list[CriterionVerdict]:
    by_index: dict[int, _WireVerdict] = {}
    for verdict in reply.verdicts:
        by_index.setdefault(verdict.criterion_index, verdict)
    skipped = sum(criterion.index not in by_index for criterion in criteria)
    if skipped:
        logger.warning(
            json.dumps(
                {
                    "step": "check_coverage",
                    "nct_id": nct_id,
                    "chunk": chunk,
                    "criteria": len(criteria),
                    "skipped": skipped,
                }
            )
        )
    return [
        _verified(nct_id, criterion.index, by_index.get(criterion.index), sentences)
        for criterion in criteria
    ]


def _verified(
    nct_id: str,
    criterion_index: int,
    wire: _WireVerdict | None,
    sentences: Sequence[str],
) -> CriterionVerdict:
    if wire is None:
        return _unknown(criterion_index, "Claude gave no verdict for this criterion.")
    if wire.verdict is Verdict.UNKNOWN:
        return _unknown(criterion_index, wire.rationale)
    problem = _evidence_problem(wire, sentences)
    if problem is not None:
        # The note and the quote are patient text, so neither is logged.
        logger.warning(
            json.dumps(
                {
                    "step": "check_evidence",
                    "nct_id": nct_id,
                    "criterion_index": criterion_index,
                    "reason": problem,
                }
            )
        )
        return _unknown(
            criterion_index,
            "The cited evidence is not in the note, so the verdict is unknown.",
        )
    return CriterionVerdict(
        criterion_index=criterion_index,
        verdict=wire.verdict,
        evidence_sentence_ids=wire.evidence_sentence_ids,
        evidence_quote=wire.evidence_quote,
        rationale=wire.rationale,
    )


def _evidence_problem(
    wire: _WireVerdict, sentences: Sequence[str]
) -> _EvidenceProblem | None:
    quote = _normalized(wire.evidence_quote or "")
    if not quote or not wire.evidence_sentence_ids:
        return "missing_evidence"
    cited = sorted(set(wire.evidence_sentence_ids))
    if any(not 0 <= i < len(sentences) for i in cited):
        return "bad_sentence_id"
    if quote not in _normalized(" ".join(sentences[i] for i in cited)):
        return "quote_not_found"
    return None


def _normalized(text: str) -> str:
    return " ".join(text.split()).casefold()


def _unknown(criterion_index: int, rationale: str) -> CriterionVerdict:
    return CriterionVerdict(
        criterion_index=criterion_index, verdict=Verdict.UNKNOWN, rationale=rationale
    )
