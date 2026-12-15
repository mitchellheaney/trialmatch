import asyncio
import json
from typing import Any

import httpx2
import pytest
from anthropic import AsyncAnthropic

from trialmatch_agent.config import get_settings
from trialmatch_agent.models import PatientProfile, PatientSex, Usage
from trialmatch_agent.note import (
    MAX_NOTE_CHARS,
    InvalidNoteError,
    NoteParseError,
    ParsedNote,
    parse_note,
)

NOTE = (
    "A 58-year-old woman with type 2 diabetes presents with a new 3 cm breast "
    "mass. Biopsy shows HER2-positive invasive ductal carcinoma. HbA1c 7.9%. "
    "She takes metformin and has never smoked."
)

PROFILE = {
    "stated_age": {"years": 58, "months": 0, "weeks": 0, "days": 0},
    "sex": "FEMALE",
    "conditions": ["HER2-positive invasive ductal carcinoma", "type 2 diabetes"],
    "key_findings": ["breast mass 3 cm", "HbA1c 7.9%", "metformin", "never smoker"],
    "search_queries": [
        "HER2-positive breast cancer",
        "HER2-positive early breast cancer neoadjuvant therapy",
        "breast cancer in patients with type 2 diabetes",
    ],
}


def reply(
    stop_reason: str, text: str | None, usage: dict[str, Any] | None = None
) -> dict[str, Any]:
    content: list[dict[str, Any]] = [
        {"type": "thinking", "thinking": "Reading the note.", "signature": "sig"}
    ]
    if text is not None:
        content.append({"type": "text", "text": text})
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": usage or {"input_tokens": 420, "output_tokens": 180},
    }


class FakeClaude:
    """Answers the Messages API with canned replies and records each request."""

    def __init__(self, *replies: dict[str, Any]) -> None:
        self.replies = list(replies)
        self.requests: list[httpx2.Request] = []
        self.client = AsyncAnthropic(
            api_key="test-key",
            max_retries=0,
            http_client=httpx2.AsyncClient(
                transport=httpx2.MockTransport(self._handle)
            ),
        )

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return httpx2.Response(200, json=self.replies.pop(0))

    def parse(self, note: str) -> ParsedNote:
        return asyncio.run(parse_note(note, self.client))


def test_returns_the_profile_claude_extracted() -> None:
    claude = FakeClaude(reply("end_turn", json.dumps(PROFILE)))

    parsed = claude.parse(NOTE)

    assert parsed.profile == PatientProfile.model_validate(PROFILE)
    assert parsed.profile.sex is PatientSex.FEMALE


@pytest.mark.parametrize(
    ("reported", "expected"),
    [
        (
            {"input_tokens": 420, "output_tokens": 180},
            Usage(input_tokens=420, output_tokens=180),
        ),
        (
            {
                "input_tokens": 420,
                "output_tokens": 180,
                "cache_read_input_tokens": None,
                "cache_creation_input_tokens": 64,
            },
            Usage(input_tokens=420, output_tokens=180, cache_creation_input_tokens=64),
        ),
    ],
    ids=["no-cache-fields", "null-and-set-cache-fields"],
)
def test_returns_the_tokens_the_call_used(
    reported: dict[str, Any], expected: Usage
) -> None:
    claude = FakeClaude(reply("end_turn", json.dumps(PROFILE), usage=reported))

    assert claude.parse(NOTE).usage == expected


def test_asks_for_the_profile_schema_with_fallbacks_and_explicit_effort() -> None:
    claude = FakeClaude(reply("end_turn", json.dumps(PROFILE)))

    claude.parse(f"  {NOTE}\n")

    [request] = claude.requests
    body = json.loads(request.content)
    assert body["model"] == "claude-opus-5-5"
    assert body["output_config"]["effort"] == "low"
    schema = body["output_config"]["format"]["schema"]
    assert set(schema["required"]) == set(PatientProfile.model_fields)
    assert body["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in request.headers["anthropic-beta"]
    assert "never real patient data" in body["system"]
    assert body["messages"] == [
        {"role": "user", "content": f"<patient_note>\n{NOTE}\n</patient_note>"}
    ]


@pytest.mark.parametrize(
    "note",
    ["", " \n\t ", "x" * (MAX_NOTE_CHARS + 1)],
    ids=["empty", "whitespace", "oversized"],
)
def test_rejects_a_bad_note_without_calling_claude(note: str) -> None:
    claude = FakeClaude()

    with pytest.raises(InvalidNoteError):
        claude.parse(note)

    assert claude.requests == []


def test_accepts_a_note_at_the_size_cap() -> None:
    claude = FakeClaude(reply("end_turn", json.dumps(PROFILE)))

    claude.parse("x" * MAX_NOTE_CHARS)

    assert len(claude.requests) == 1


@pytest.mark.parametrize(
    ("stop_reason", "text"),
    [
        ("refusal", None),
        ("max_tokens", json.dumps(PROFILE)[:40]),
        ("max_tokens", json.dumps(PROFILE)),
    ],
    ids=["refusal", "max_tokens-truncated", "max_tokens-even-if-valid"],
)
def test_raises_when_claude_stops_early(stop_reason: str, text: str | None) -> None:
    claude = FakeClaude(reply(stop_reason, text))

    with pytest.raises(NoteParseError) as raised:
        claude.parse(NOTE)

    assert raised.value.stop_reason == stop_reason


def test_raises_when_the_profile_breaks_a_bound_the_schema_drops() -> None:
    six_queries = {**PROFILE, "search_queries": [f"query {i}" for i in range(6)]}
    claude = FakeClaude(reply("end_turn", json.dumps(six_queries)))

    with pytest.raises(NoteParseError) as raised:
        claude.parse(NOTE)

    assert raised.value.stop_reason == "end_turn"


@pytest.mark.live
def test_live_parse_of_a_synthetic_note() -> None:
    api_key = get_settings().anthropic_api_key.get_secret_value()

    parsed = asyncio.run(parse_note(NOTE, AsyncAnthropic(api_key=api_key)))
    profile = parsed.profile

    print(parsed.model_dump_json(indent=2))
    assert profile.age_months == 696
    assert profile.sex is PatientSex.FEMALE
    assert any("breast" in condition.lower() for condition in profile.conditions)
    assert all(len(query.split()) <= 15 for query in profile.search_queries)
