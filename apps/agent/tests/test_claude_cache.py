import asyncio
import json
from pathlib import Path

import httpx2
import pytest
from anthropic import APIStatusError, AsyncAnthropic
from anthropic.types import Message
from test_eligibility_criteria import sse, verdict
from test_note import reply

from trialmatch_agent.evals.claude_cache import CachingTransport
from trialmatch_agent.models import Usage

STREAMED_USAGE = Usage(input_tokens=40, output_tokens=210, cache_read_input_tokens=900)
STREAM = sse("end_turn", [verdict(0, "unknown")], usage=STREAMED_USAGE)


class Upstream:
    """A fake Messages API that counts the requests reaching it."""

    def __init__(self, *responses: httpx2.Response) -> None:
        self.responses = list(responses)
        self.requests = 0

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests += 1
        return self.responses.pop(0)


def json_reply(text: str = "{}", model: str = "claude-opus-5-5") -> httpx2.Response:
    message = reply("end_turn", text) | {"model": model}
    return httpx2.Response(200, json=message)


def stream_reply(body: str = STREAM) -> httpx2.Response:
    return httpx2.Response(
        200, text=body, headers={"content-type": "text/event-stream"}
    )


def cached(
    upstream: Upstream, directory: Path, *, refresh: bool = False
) -> tuple[AsyncAnthropic, CachingTransport]:
    transport = CachingTransport(
        httpx2.MockTransport(upstream.handle), directory, refresh=refresh
    )
    client = AsyncAnthropic(
        api_key="test-key",
        max_retries=0,
        http_client=httpx2.AsyncClient(transport=transport),
    )
    return client, transport


def create(client: AsyncAnthropic, note: str = "A note.") -> Message:
    return asyncio.run(
        client.messages.create(
            model="claude-opus-5-5",
            max_tokens=100,
            messages=[{"role": "user", "content": note}],
        )
    )


def stream(client: AsyncAnthropic) -> Message:
    async def final() -> Message:
        async with client.messages.stream(
            model="claude-haiku-5-5",
            max_tokens=100,
            messages=[{"role": "user", "content": "A note."}],
        ) as events:
            async for _ in events:
                pass
            return await events.get_final_message()

    return asyncio.run(final())


def text_of(message: Message) -> str:
    return "".join(b.text for b in message.content if b.type == "text")


def test_an_identical_request_is_replayed_without_calling_upstream(
    tmp_path: Path,
) -> None:
    upstream = Upstream(json_reply('{"first": true}'))
    client, transport = cached(upstream, tmp_path)

    first = create(client)
    second = create(client)

    assert upstream.requests == 1
    assert text_of(second) == text_of(first) == '{"first": true}'
    assert [call.cache_hit for call in transport.calls] == [False, True]


def test_a_request_with_a_different_body_misses(tmp_path: Path) -> None:
    upstream = Upstream(json_reply("{}"), json_reply("{}"))
    client, _ = cached(upstream, tmp_path)

    create(client, "One note.")
    create(client, "Another note.")

    assert upstream.requests == 2


def test_an_error_reply_is_never_stored(tmp_path: Path) -> None:
    overloaded = httpx2.Response(529, json={"type": "error", "error": {}})
    upstream = Upstream(overloaded, json_reply("{}"))
    client, transport = cached(upstream, tmp_path)

    with pytest.raises(APIStatusError):
        create(client)
    create(client)

    assert upstream.requests == 2
    assert [call.cache_hit for call in transport.calls] == [False]


def test_a_stream_that_ends_in_an_error_event_is_never_stored(
    tmp_path: Path,
) -> None:
    failed = (
        'event: message_start\ndata: {"type": "message_start", "message": '
        '{"id": "msg_test", "type": "message", "role": "assistant", "model": '
        '"claude-haiku-5-5", "content": [], "stop_reason": null, '
        '"stop_sequence": null, "usage": {"input_tokens": 1, "output_tokens": 1}}}'
        '\n\nevent: error\ndata: {"type": "error", "error": {"type": '
        '"overloaded_error", "message": "Overloaded"}}\n\n'
    )
    upstream = Upstream(stream_reply(failed), stream_reply())
    client, _ = cached(upstream, tmp_path)

    with pytest.raises(APIStatusError):
        stream(client)
    stream(client)

    assert upstream.requests == 2


def test_refresh_skips_stored_replies_but_stores_new_ones(tmp_path: Path) -> None:
    create(cached(Upstream(json_reply('{"old": true}')), tmp_path)[0])

    refreshing = Upstream(json_reply('{"new": true}'))
    refreshed = create(cached(refreshing, tmp_path, refresh=True)[0])
    replayed = create(cached(Upstream(), tmp_path)[0])

    assert refreshing.requests == 1
    assert text_of(refreshed) == text_of(replayed) == '{"new": true}'


def test_a_replayed_stream_gives_the_sdk_the_same_final_message(
    tmp_path: Path,
) -> None:
    live = stream(cached(Upstream(stream_reply()), tmp_path)[0])
    # An empty upstream fails any request that reaches it.
    replayed = stream(cached(Upstream(), tmp_path)[0])

    assert replayed == live
    assert json.loads(text_of(replayed))["verdicts"][0]["verdict"] == "unknown"


def test_meters_the_replying_model_and_usage_of_a_json_reply(
    tmp_path: Path,
) -> None:
    # A server-side fallback answers with another model than the request named.
    client, transport = cached(
        Upstream(json_reply(model="claude-sonnet-5-5")), tmp_path
    )

    create(client)

    [call] = transport.calls
    assert (call.model, call.usage) == (
        "claude-sonnet-5-5",
        Usage(input_tokens=420, output_tokens=180),
    )


def test_meters_a_stream_from_its_start_and_final_delta(tmp_path: Path) -> None:
    client, transport = cached(Upstream(stream_reply()), tmp_path)

    stream(client)
    stream(client)

    assert [(c.model, c.usage, c.cache_hit) for c in transport.calls] == [
        ("claude-haiku-5-5", STREAMED_USAGE, False),
        ("claude-haiku-5-5", STREAMED_USAGE, True),
    ]
