import asyncio
import datetime
import json
import re
import time
from collections.abc import Sequence
from typing import Any

import httpx2
import pytest
from anthropic import AsyncAnthropic

from trialmatch_agent.config import get_settings
from trialmatch_agent.criteria_splitter import split_criteria
from trialmatch_agent.eligibility_criteria import (
    TrialCheck,
    TrialCheckError,
    check_trials,
)
from trialmatch_agent.encoders.bm25 import pinned_bm25
from trialmatch_agent.encoders.remote import RemoteEncoders
from trialmatch_agent.models import (
    CriterionType,
    CriterionVerdict,
    PatientProfile,
    PatientSex,
    StatedAge,
    Trial,
    TrialSex,
    Usage,
    Verdict,
)
from trialmatch_agent.qdrant.client import make_qdrant_client
from trialmatch_agent.rerank import rerank
from trialmatch_agent.retrieve import retrieve

NOTE = (
    "A 58-year-old postmenopausal woman has metastatic breast cancer. Biopsy "
    "showed HER2-positive disease (IHC 3+).\nShe progressed after trastuzumab. "
    "ECOG performance status is 1"
)

ELIGIBILITY = """\
Inclusion Criteria:
* Metastatic breast cancer
* HER2-negative disease
Exclusion Criteria:
* Pregnancy"""


def trial(n: int, eligibility_text: str = ELIGIBILITY) -> Trial:
    return Trial(
        nct_id=f"NCT{n:08d}",
        title=f"Trial {n}",
        conditions=["Breast Cancer"],
        interventions=["Tucatinib"],
        summary=f"Summary of trial {n}.",
        eligibility_text=eligibility_text,
        min_age_years=None,
        max_age_years=None,
        sex=TrialSex.ALL,
        status="RECRUITING",
        last_updated=datetime.date(2026, 1, 15),
    )


def verdict(
    index: int,
    value: str,
    ids: list[int] | None = None,
    quote: str | None = None,
) -> dict[str, Any]:
    return {
        "criterion_index": index,
        "verdict": value,
        "evidence_sentence_ids": ids or [],
        "evidence_quote": quote,
        "rationale": f"Rationale for criterion {index}.",
    }


ALL_UNKNOWN = [verdict(i, "unknown") for i in range(3)]


def covering(*given: dict[str, Any]) -> list[dict[str, Any]]:
    """The given verdicts plus an unknown one for every criterion they skip."""
    answered = {v["criterion_index"] for v in given}
    return [*given, *(verdict(i, "unknown") for i in range(3) if i not in answered)]


DEFAULT_USAGE = Usage(input_tokens=500, output_tokens=200)


def sse(
    stop_reason: str,
    verdicts: list[dict[str, Any]] | None = None,
    *,
    text: str | None = None,
    model: str = "claude-haiku-5-5",
    usage: Usage = DEFAULT_USAGE,
) -> str:
    """A streamed Messages API reply, as server-sent events."""
    if text is None and verdicts is not None:
        text = json.dumps({"verdicts": verdicts})
    start_usage = {
        "input_tokens": usage.input_tokens,
        "output_tokens": 1,
        "cache_read_input_tokens": usage.cache_read_input_tokens,
        "cache_creation_input_tokens": usage.cache_creation_input_tokens,
    }
    events: list[dict[str, Any]] = [
        {
            "type": "message_start",
            "message": {
                "id": "msg_test",
                "type": "message",
                "role": "assistant",
                "model": model,
                "content": [],
                "stop_reason": None,
                "stop_sequence": None,
                "usage": start_usage,
            },
        }
    ]
    if text is not None:
        events += [
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
            {
                "type": "content_block_delta",
                "index": 0,
                "delta": {"type": "text_delta", "text": text},
            },
            {"type": "content_block_stop", "index": 0},
        ]
    events += [
        {
            "type": "message_delta",
            "delta": {"stop_reason": stop_reason, "stop_sequence": None},
            "usage": {"output_tokens": usage.output_tokens},
        },
        {"type": "message_stop"},
    ]
    return "".join(
        f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events
    )


class FakeClaude:
    """Streams canned replies per trial and records each request body.

    Replies are keyed by NCT id, or by (NCT id, first criterion index in the
    request) to answer one chunk of a long trial.
    """

    def __init__(self, replies: dict[str | tuple[str, int], list[str]]) -> None:
        self.replies = {key: list(queue) for key, queue in replies.items()}
        self.bodies: list[dict[str, Any]] = []
        self.hold_first: asyncio.Event | None = None
        self.client = AsyncAnthropic(
            api_key="test-key",
            max_retries=0,
            http_client=httpx2.AsyncClient(
                transport=httpx2.MockTransport(self._handle)
            ),
        )

    async def _handle(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.bodies.append(body)
        if len(self.bodies) == 1 and self.hold_first is not None:
            await self.hold_first.wait()
        chunk = (nct_id_of(body), criterion_indexes(body)[0])
        key = chunk if chunk in self.replies else chunk[0]
        return httpx2.Response(
            200,
            text=self.replies[key].pop(0),
            headers={"content-type": "text/event-stream"},
        )

    def check(self, trials: Sequence[Trial], note: str = NOTE) -> list[TrialCheck]:
        return asyncio.run(check_trials(note, trials, self.client))


def nct_id_of(body: dict[str, Any]) -> str:
    match = re.search(r"NCT\d{8}", body["messages"][0]["content"][1]["text"])
    assert match is not None
    return match[0]


def criterion_indexes(body: dict[str, Any]) -> list[int]:
    criteria = body["messages"][0]["content"][1]["text"]
    return [int(i) for i in re.findall(r"^\[(\d+)\] \(", criteria, re.MULTILINE)]


def check_one(*replies: str) -> tuple[TrialCheck, FakeClaude]:
    claude = FakeClaude({"NCT00000001": list(replies)})
    [result] = claude.check([trial(1)])
    return result, claude


def test_retries_an_incomplete_reply_once_and_uses_the_retry() -> None:
    reply = covering(verdict(0, "met", [0], "metastatic breast cancer"))

    result, claude = check_one(
        sse("end_turn", []),
        sse("end_turn", reply, model="claude-sonnet-5-5"),
    )

    assert [body["model"] for body in claude.bodies] == [
        "claude-haiku-5-5",
        "claude-sonnet-5-5",
    ]
    assert result.verdicts[0].verdict is Verdict.MET


def test_returns_one_verdict_per_criterion_even_when_the_retry_skips_some() -> None:
    reply = [
        verdict(2, "not_met", [0], "postmenopausal woman"),
        verdict(0, "met", [0], "metastatic breast cancer"),
        verdict(7, "met", [0], "metastatic breast cancer"),
    ]

    result, claude = check_one(
        sse("end_turn", reply), sse("end_turn", reply, model="claude-sonnet-5-5")
    )

    assert len(claude.bodies) == 2
    assert result.criteria == split_criteria(ELIGIBILITY)
    assert result.verdicts == [
        CriterionVerdict(
            criterion_index=0,
            verdict=Verdict.MET,
            evidence_sentence_ids=[0],
            evidence_quote="metastatic breast cancer",
            rationale="Rationale for criterion 0.",
        ),
        CriterionVerdict(
            criterion_index=1,
            verdict=Verdict.UNKNOWN,
            rationale="Claude gave no verdict for this criterion.",
        ),
        CriterionVerdict(
            criterion_index=2,
            verdict=Verdict.NOT_MET,
            evidence_sentence_ids=[0],
            evidence_quote="postmenopausal woman",
            rationale="Rationale for criterion 2.",
        ),
    ]


@pytest.mark.parametrize(
    ("ids", "quote"),
    [
        ([1], "HER2-positive disease"),
        ([1], "her2-POSITIVE \n  disease"),
        ([2, 1], "(IHC 3+). She progressed"),
    ],
    ids=["exact", "spacing-and-case", "across-cited-sentences"],
)
def test_keeps_a_decisive_verdict_whose_quote_is_in_the_cited_sentences(
    ids: list[int], quote: str
) -> None:
    result, _ = check_one(sse("end_turn", covering(verdict(1, "not_met", ids, quote))))

    kept = result.verdicts[1]
    assert kept.verdict is Verdict.NOT_MET
    assert kept.evidence_sentence_ids == ids
    assert kept.evidence_quote == quote


@pytest.mark.parametrize(
    ("ids", "quote"),
    [
        ([1], "HER2-negative disease"),
        ([1], "progressed after trastuzumab"),
        ([9], "HER2-positive disease"),
        ([-1], "ECOG performance status is 1"),
        ([1], None),
        ([1], "   "),
        ([], "HER2-positive disease"),
    ],
    ids=[
        "invented-quote",
        "quote-from-uncited-sentence",
        "sentence-id-past-the-end",
        "negative-sentence-id",
        "no-quote",
        "blank-quote",
        "no-sentence-ids",
    ],
)
def test_a_decisive_verdict_without_verifiable_evidence_becomes_unknown(
    ids: list[int], quote: str | None
) -> None:
    result, _ = check_one(sse("end_turn", covering(verdict(1, "met", ids, quote))))

    downgraded = result.verdicts[1]
    assert downgraded.verdict is Verdict.UNKNOWN
    assert downgraded.evidence_sentence_ids == []
    assert downgraded.evidence_quote is None


def test_an_unknown_verdict_carries_no_evidence() -> None:
    reply = covering(verdict(0, "unknown", [0], "metastatic breast cancer"))

    result, _ = check_one(sse("end_turn", reply))

    assert result.verdicts[0].verdict is Verdict.UNKNOWN
    assert result.verdicts[0].evidence_quote is None
    assert result.verdicts[0].rationale == "Rationale for criterion 0."


def test_numbers_the_note_by_sentence_and_line() -> None:
    claude = FakeClaude({"NCT00000001": [sse("end_turn", ALL_UNKNOWN)]})

    claude.check([trial(1)], note=f"Medications: letrozole\n\n  {NOTE}  ")

    note_block = claude.bodies[0]["messages"][0]["content"][0]["text"]
    assert note_block == (
        "<patient_note>\n"
        "[0] Medications: letrozole\n"
        "[1] A 58-year-old postmenopausal woman has metastatic breast cancer.\n"
        "[2] Biopsy showed HER2-positive disease (IHC 3+).\n"
        "[3] She progressed after trastuzumab.\n"
        "[4] ECOG performance status is 1\n"
        "</patient_note>"
    )


def test_caches_one_prefix_of_instructions_and_note_across_trials() -> None:
    trials = [trial(n) for n in range(1, 4)]
    claude = FakeClaude({t.nct_id: [sse("end_turn", ALL_UNKNOWN)] for t in trials})

    claude.check(trials)

    def prefix(body: dict[str, Any]) -> Any:
        return [
            body[key] for key in ("model", "system", "output_config", "max_tokens")
        ] + [body["messages"][0]["content"][0]]

    assert len(claude.bodies) == 3
    assert all(prefix(body) == prefix(claude.bodies[0]) for body in claude.bodies)
    for body in claude.bodies:
        note, criteria = body["messages"][0]["content"]
        assert note["cache_control"] == {"type": "ephemeral"}
        assert note["text"].startswith("<patient_note>")
        assert "cache_control" not in criteria
        assert "[1] (inclusion) HER2-negative disease" in criteria["text"]
        assert "[2] (exclusion) Pregnancy" in criteria["text"]


def test_asks_haiku_at_low_effort_for_the_verdict_schema() -> None:
    _, claude = check_one(sse("end_turn", ALL_UNKNOWN))

    [body] = claude.bodies
    assert body["model"] == "claude-haiku-5-5"
    assert body["stream"] is True
    assert body["output_config"]["effort"] == "low"
    schema = body["output_config"]["format"]["schema"]
    assert schema["required"] == ["verdicts"]
    assert not {"temperature", "fallbacks", "thinking"} & body.keys()
    assert "never real patient data" in body["system"]


def test_sends_the_other_trials_only_once_the_first_call_has_started() -> None:
    trials = [trial(n) for n in range(1, 4)]
    claude = FakeClaude({t.nct_id: [sse("end_turn", ALL_UNKNOWN)] for t in trials})

    async def scenario() -> list[TrialCheck]:
        claude.hold_first = asyncio.Event()
        running = asyncio.create_task(check_trials(NOTE, trials, claude.client))
        await asyncio.sleep(0.2)
        held = [nct_id_of(body) for body in claude.bodies]
        claude.hold_first.set()
        results = await running
        assert held == [trials[0].nct_id]
        return results

    results = asyncio.run(scenario())

    assert len(claude.bodies) == 3
    assert [r.trial for r in results] == trials


def test_retries_a_haiku_refusal_once_on_sonnet_and_sums_usage() -> None:
    haiku_usage = Usage(
        input_tokens=40, output_tokens=5, cache_creation_input_tokens=600
    )
    sonnet_usage = Usage(input_tokens=640, output_tokens=300)
    reply = covering(verdict(0, "met", [0], "metastatic breast cancer"))

    result, claude = check_one(
        sse("refusal", usage=haiku_usage),
        sse("end_turn", reply, model="claude-sonnet-5-5", usage=sonnet_usage),
    )

    assert [body["model"] for body in claude.bodies] == [
        "claude-haiku-5-5",
        "claude-sonnet-5-5",
    ]
    haiku, sonnet = claude.bodies
    assert {**haiku, "model": None} == {**sonnet, "model": None}
    assert result.verdicts[0].verdict is Verdict.MET
    assert result.usage == Usage(
        input_tokens=680,
        output_tokens=305,
        cache_read_input_tokens=0,
        cache_creation_input_tokens=600,
    )


@pytest.mark.parametrize(
    ("replies", "stop_reason", "calls"),
    [
        ([sse("refusal"), sse("refusal", model="claude-sonnet-5-5")], "refusal", 2),
        ([sse("max_tokens", text='{"verdicts": [')], "max_tokens", 1),
        ([sse("max_tokens", ALL_UNKNOWN)], "max_tokens", 1),
        ([sse("end_turn", text='{"verdicts": "none"}')], "end_turn", 1),
    ],
    ids=[
        "refused-twice",
        "max_tokens-truncated",
        "max_tokens-even-if-valid",
        "breaks-the-schema",
    ],
)
def test_raises_when_no_usable_verdicts_come_back(
    replies: list[str], stop_reason: str, calls: int
) -> None:
    claude = FakeClaude({"NCT00000001": replies})

    with pytest.raises(TrialCheckError) as raised:
        claude.check([trial(1)])

    assert raised.value.stop_reason == stop_reason
    assert len(claude.bodies) == calls


def test_one_failed_trial_fails_the_whole_check() -> None:
    trials = [trial(1), trial(2)]
    claude = FakeClaude(
        {
            "NCT00000001": [sse("end_turn", ALL_UNKNOWN)],
            "NCT00000002": [sse("max_tokens")],
        }
    )

    with pytest.raises(TrialCheckError) as raised:
        claude.check(trials)

    assert raised.value.stop_reason == "max_tokens"


def test_a_trial_without_criteria_makes_no_call_and_does_not_block_the_rest() -> None:
    empty, full = trial(1, eligibility_text="  \n"), trial(2)
    claude = FakeClaude({full.nct_id: [sse("end_turn", ALL_UNKNOWN)]})

    async def scenario() -> list[TrialCheck]:
        return await asyncio.wait_for(
            check_trials(NOTE, [empty, full], claude.client), timeout=5
        )

    first, second = asyncio.run(scenario())

    assert first == TrialCheck(trial=empty, criteria=[], verdicts=[], usage=Usage())
    assert [nct_id_of(body) for body in claude.bodies] == [full.nct_id]
    assert len(second.verdicts) == 3


def test_no_trials_makes_no_call() -> None:
    claude = FakeClaude({})

    assert claude.check([]) == []
    assert claude.bodies == []


def long_trial(n: int, criteria: int) -> Trial:
    lines = "\n".join(f"* Requirement number {i}" for i in range(criteria))
    return trial(n, eligibility_text=f"Inclusion Criteria:\n{lines}")


def chunk_reply(
    start: int, stop: int, *, model: str = "claude-haiku-5-5", usage: Usage
) -> str:
    """Unknown verdicts for criteria start to stop - 1."""
    verdicts = [verdict(i, "unknown") for i in range(start, stop)]
    return sse("end_turn", verdicts, model=model, usage=usage)


@pytest.mark.parametrize(
    ("criteria", "chunks"),
    [
        (40, [range(0, 40)]),
        (41, [range(0, 40), range(40, 41)]),
        (95, [range(0, 40), range(40, 80), range(80, 95)]),
    ],
)
def test_checks_a_long_trial_in_chunks_of_forty_and_merges_them(
    criteria: int, chunks: list[range]
) -> None:
    long = long_trial(1, criteria)
    claude = FakeClaude(
        {
            (long.nct_id, chunk.start): [
                chunk_reply(chunk.start, chunk.stop, usage=Usage(input_tokens=10**k))
            ]
            for k, chunk in enumerate(chunks)
        }
    )

    [result] = claude.check([long])

    assert sorted(criterion_indexes(body) for body in claude.bodies) == [
        list(chunk) for chunk in chunks
    ]
    assert [v.criterion_index for v in result.verdicts] == list(range(criteria))
    assert [v.rationale for v in result.verdicts] == [
        f"Rationale for criterion {i}." for i in range(criteria)
    ]
    assert result.criteria == split_criteria(long.eligibility_text)
    assert result.usage == Usage(input_tokens=sum(10**k for k in range(len(chunks))))


def test_retries_only_the_chunk_that_comes_back_incomplete() -> None:
    long = long_trial(1, 80)
    claude = FakeClaude(
        {
            (long.nct_id, 0): [chunk_reply(0, 40, usage=Usage(input_tokens=1))],
            (long.nct_id, 40): [
                chunk_reply(40, 50, usage=Usage(input_tokens=10)),
                chunk_reply(
                    40, 80, model="claude-sonnet-5-5", usage=Usage(input_tokens=100)
                ),
            ],
        }
    )

    [result] = claude.check([long])

    calls = sorted((criterion_indexes(b)[0], b["model"]) for b in claude.bodies)
    assert calls == [
        (0, "claude-haiku-5-5"),
        (40, "claude-haiku-5-5"),
        (40, "claude-sonnet-5-5"),
    ]
    assert [v.criterion_index for v in result.verdicts] == list(range(80))
    assert all(
        v.rationale == f"Rationale for criterion {v.criterion_index}."
        for v in result.verdicts
    )
    assert result.usage == Usage(input_tokens=111)


def test_sends_every_other_chunk_only_once_the_first_call_has_started() -> None:
    long, short = long_trial(1, 95), trial(2)
    usage = Usage(input_tokens=1)
    claude = FakeClaude(
        {
            (long.nct_id, 0): [chunk_reply(0, 40, usage=usage)],
            (long.nct_id, 40): [chunk_reply(40, 80, usage=usage)],
            (long.nct_id, 80): [chunk_reply(80, 95, usage=usage)],
            short.nct_id: [sse("end_turn", ALL_UNKNOWN)],
        }
    )

    async def scenario() -> list[TrialCheck]:
        claude.hold_first = asyncio.Event()
        running = asyncio.create_task(check_trials(NOTE, [long, short], claude.client))
        await asyncio.sleep(0.2)
        held = [(nct_id_of(b), criterion_indexes(b)[0]) for b in claude.bodies]
        claude.hold_first.set()
        results = await running
        assert held == [(long.nct_id, 0)]
        return results

    results = asyncio.run(scenario())

    assert len(claude.bodies) == 4
    note_blocks = [body["messages"][0]["content"][0] for body in claude.bodies]
    assert all(block == note_blocks[0] for block in note_blocks)
    assert note_blocks[0]["cache_control"] == {"type": "ephemeral"}
    assert [r.trial for r in results] == [long, short]
    assert [len(r.verdicts) for r in results] == [95, 3]


LIVE_NOTE = (
    "A 58-year-old postmenopausal woman has metastatic breast cancer. The "
    "primary tumour was HER2-positive invasive ductal carcinoma (IHC 3+). CT "
    "shows new liver metastases. Her disease progressed after first-line "
    "trastuzumab, pertuzumab and docetaxel. ECOG performance status is 1."
)
HER2 = re.compile(r"\bHER-?2\b", re.IGNORECASE)
REQUIRES_HER2_NEGATIVE = re.compile(
    r"\bHER-?2[\s-]*(?:negative|non-?amplified|-(?!\w))", re.IGNORECASE
)
# Anchored at the start so an exclusion that only mentions HER2-positive
# status in an exception ("... unless both tumours were HER2-positive") does
# not count as excluding HER2-positive disease.
EXCLUDES_HER2_POSITIVE = re.compile(
    r"^(?:(?:patients?\s+with|known|documented)\s+)?"
    r"HER-?2[\s-]*(?:positive|overexpress\w*|amplified|\+)",
    re.IGNORECASE,
)


@pytest.mark.live
def test_live_check_marks_her2_negative_trials_as_failing() -> None:
    patient = PatientProfile(
        stated_age=StatedAge(years=58, months=0, weeks=0, days=0),
        sex=PatientSex.FEMALE,
        conditions=["metastatic breast cancer"],
        key_findings=["HER2 positive", "liver metastases", "prior trastuzumab"],
        search_queries=[
            "HER2-positive metastatic breast cancer",
            "breast cancer liver metastases after trastuzumab",
            "postmenopausal woman advanced breast cancer second-line therapy",
        ],
    )
    encoders = RemoteEncoders()
    qdrant = make_qdrant_client(get_settings())
    try:
        candidates = retrieve(qdrant, patient, dense=encoders, sparse=pinned_bm25())
    finally:
        qdrant.close()
    ranked = rerank(encoders, patient, candidates)
    client = AsyncAnthropic(api_key=get_settings().anthropic_api_key.get_secret_value())

    started = time.perf_counter()
    checks = asyncio.run(check_trials(LIVE_NOTE, ranked, client))
    elapsed = time.perf_counter() - started

    print(f"\ncheck_trials of {len(checks)} trials took {elapsed:.1f}s")
    total = Usage()
    for check in checks:
        total += check.usage
        counts = {v: sum(x.verdict is v for x in check.verdicts) for v in Verdict}
        print(
            f"\n{check.trial.nct_id} {check.trial.title}\n"
            f"  met {counts[Verdict.MET]}, not_met {counts[Verdict.NOT_MET]}, "
            f"unknown {counts[Verdict.UNKNOWN]}; {check.usage}"
        )
        for criterion, v in zip(check.criteria, check.verdicts, strict=True):
            if HER2.search(criterion.text):
                print(f"  [{criterion.type} {v.verdict}] {criterion.text}")
    print(f"\ntotal {total}")

    for check in checks:
        assert [v.criterion_index for v in check.verdicts] == [
            c.index for c in check.criteria
        ]
    for check in checks[1:]:
        if check.criteria:
            assert check.usage.cache_read_input_tokens > 0, check.trial.nct_id
    her2_gated: dict[CriterionType, list[str]] = {
        CriterionType.INCLUSION: [],
        CriterionType.EXCLUSION: [],
    }
    for check in checks:
        for criterion, v in zip(check.criteria, check.verdicts, strict=True):
            if criterion.type is CriterionType.INCLUSION and (
                REQUIRES_HER2_NEGATIVE.search(criterion.text)
            ):
                her2_gated[criterion.type].append(check.trial.nct_id)
                assert v.verdict is Verdict.NOT_MET, (check.trial.nct_id, criterion)
            if criterion.type is CriterionType.EXCLUSION and (
                EXCLUDES_HER2_POSITIVE.search(criterion.text)
            ):
                her2_gated[criterion.type].append(check.trial.nct_id)
                assert v.verdict is Verdict.MET, (check.trial.nct_id, criterion)
    print(f"HER2-gated criteria by trial: {her2_gated}")
    assert her2_gated[CriterionType.INCLUSION], "no trial required HER2-negative"
