"""Turn a patient note into the PatientProfile that drives retrieval."""

import json
import logging
import time

from anthropic import AsyncAnthropic, transform_schema
from pydantic import BaseModel, ConfigDict, ValidationError

from trialmatch_agent.models import PatientProfile, Usage

logger = logging.getLogger(__name__)

MODEL = "claude-opus-5-5"
# TREC topics run to about 2,000 characters; this leaves room for longer
# Synthea notes while bounding the cost of one call.
MAX_NOTE_CHARS = 20_000
# Thinking is always on and counts against max_tokens, so leave room for it
# on top of a profile JSON of a few hundred tokens.
_MAX_TOKENS = 8_192
_TIMEOUT_SECONDS = 60.0

_PROFILE_SCHEMA = transform_schema(PatientProfile)

_SYSTEM_PROMPT = """\
You read a patient note and extract a profile used to search for recruiting \
clinical trials. The note is synthetic or comes from a public benchmark (TREC \
Clinical Trials, Synthea). It is never real patient data.

Fill the profile from the note alone. Never invent a fact the note does not state.

- stated_age: the patient's age exactly as the note writes it, split into \
years, months, weeks and days, with 0 for each unit the note does not use. A \
58-year-old is years 58. "2 years 3 months" is years 2 and months 3. "10 days \
old" is days 10. Copy the numbers; never convert between units. Null if the \
note gives no age.
- sex: FEMALE or MALE when the note states it or makes it clear (for example \
with she or he). OTHER when the note states a sex that is neither (for \
example intersex). Null otherwise; they/them alone does not imply OTHER.
- conditions: the patient's current diagnoses and suspected diagnoses, in \
standard clinical terms, most important first.
- key_findings: other facts eligibility criteria often test, as short \
phrases: lab and vital values with units, current medications, prior \
treatments and procedures, pregnancy, smoking, functional status. Copy \
numbers exactly.
- search_queries: 3 to 5 search queries for trials this patient might join, \
each under 15 words. Lead with the main condition, then vary the angle \
(condition with a key finding, a stage or subtype, an important comorbidity). \
Plain clinical terms, no boolean operators."""


class ParsedNote(BaseModel):
    """The profile extracted from a note and the tokens the call used."""

    model_config = ConfigDict(frozen=True)

    profile: PatientProfile
    usage: Usage


class InvalidNoteError(ValueError):
    """The note is empty or longer than MAX_NOTE_CHARS; Claude was not called."""


class NoteParseError(RuntimeError):
    """Claude returned no usable profile: it refused, ran out, or broke the schema."""

    def __init__(self, message: str, stop_reason: str | None) -> None:
        super().__init__(message)
        self.stop_reason = stop_reason


async def parse_note(note: str, client: AsyncAnthropic) -> ParsedNote:
    """Extract a PatientProfile from a synthetic or benchmark patient note."""
    note = note.strip()
    if not note:
        raise InvalidNoteError("the patient note is empty")
    if len(note) > MAX_NOTE_CHARS:
        raise InvalidNoteError(
            f"the patient note has {len(note)} characters; the limit is "
            f"{MAX_NOTE_CHARS}"
        )

    started = time.perf_counter()
    # messages.parse() validates the JSON inside the SDK call, so a reply cut
    # off at max_tokens would surface as a bare ValidationError before we could
    # read stop_reason. create() plus our own validation keeps that order.
    response = await client.beta.messages.create(
        model=MODEL,
        max_tokens=_MAX_TOKENS,
        system=_SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": f"<patient_note>\n{note}\n</patient_note>"}
        ],
        # Extraction from one short note needs little reasoning, and this call
        # sits on the interactive /match path, so low effort keeps it fast.
        output_config={
            "effort": "low",
            "format": {"type": "json_schema", "schema": _PROFILE_SCHEMA},
        },
        fallbacks="default",
        betas=["server-side-fallback-2026-07-01"],
        timeout=_TIMEOUT_SECONDS,
    )
    usage = Usage.from_api(response.usage)
    logger.info(
        json.dumps(
            {
                "step": "parse_note",
                "model": response.model,
                "stop_reason": response.stop_reason,
                "duration_ms": round((time.perf_counter() - started) * 1000),
                **usage.model_dump(),
            }
        )
    )

    if response.stop_reason != "end_turn":
        raise NoteParseError(
            f"Claude stopped with {response.stop_reason!r} before finishing the "
            "profile",
            response.stop_reason,
        )
    text = "".join(block.text for block in response.content if block.type == "text")
    try:
        profile = PatientProfile.model_validate_json(text)
    except ValidationError as error:
        # The schema sent to Claude cannot carry every constraint (the SDK
        # moves bounds such as 3 to 5 search queries into a description).
        raise NoteParseError(
            "Claude's profile does not match PatientProfile", response.stop_reason
        ) from error
    return ParsedNote(profile=profile, usage=usage)
