"""An HTTP transport for AsyncAnthropic that caches replies and meters every call.

Pass it as `AsyncAnthropic(http_client=httpx2.AsyncClient(transport=...))`.
A reply is keyed by everything that shapes it (the request body, which holds
the model, prompt, schema, note and trial, plus the path and beta header), so
a change to any of them misses and a stale reply is never replayed. Only
complete 200 replies are stored, one file per key, so concurrent topics never
write the same file.
"""

import hashlib
import json
import os
import tempfile
import time
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any

import httpx2
from pydantic import BaseModel, ConfigDict

from trialmatch_agent.models import Usage

_SSE = "text/event-stream"
# The replayed body is already decoded and complete, so these would lie.
_DROPPED_HEADERS = frozenset(
    {"content-encoding", "content-length", "transfer-encoding"}
)


class ClaudeCall(BaseModel):
    """One Messages API call: the model that answered, its usage, and its source."""

    model_config = ConfigDict(frozen=True)

    model: str
    usage: Usage
    cache_hit: bool
    duration_ms: float


class _StoredReply(BaseModel):
    content_type: str
    body: str


class CachingTransport(httpx2.AsyncBaseTransport):
    """Replays stored 200 replies, stores new ones, and records each call in calls."""

    def __init__(
        self, inner: httpx2.AsyncBaseTransport, directory: Path, *, refresh: bool
    ) -> None:
        self._inner = inner
        self._directory = directory
        # refresh still stores replies, so the next run reads the new ones.
        self._refresh = refresh
        self.calls: list[ClaudeCall] = []

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        """The stored reply for request, or the inner transport's, recorded."""
        body = await request.aread()
        path = self._directory / f"{_key(request, body)}.json"
        started = time.perf_counter()
        if not self._refresh and path.exists():
            stored = _StoredReply.model_validate_json(path.read_bytes())
            content = stored.body.encode()
            self._record(stored.content_type, content, started, cache_hit=True)
            return httpx2.Response(
                200, headers={"content-type": stored.content_type}, content=content
            )

        response = await self._inner.handle_async_request(request)
        if response.status_code != 200:
            return response
        content_type = response.headers.get("content-type", "")

        def complete(content: bytes) -> None:
            if not _is_complete(content_type, content):
                return
            self._store(
                path, _StoredReply(content_type=content_type, body=content.decode())
            )
            self._record(content_type, content, started, cache_hit=False)

        headers = [
            (name, value)
            for name, value in response.headers.multi_items()
            if name.lower() not in _DROPPED_HEADERS
        ]
        return httpx2.Response(
            200,
            headers=headers,
            stream=_Recorded(response, complete),
            extensions=response.extensions,
        )

    async def aclose(self) -> None:
        """Close the inner transport."""
        await self._inner.aclose()

    def _record(
        self, content_type: str, content: bytes, started: float, *, cache_hit: bool
    ) -> None:
        model, usage = _model_and_usage(content_type, content)
        self.calls.append(
            ClaudeCall(
                model=model,
                usage=usage,
                cache_hit=cache_hit,
                duration_ms=round((time.perf_counter() - started) * 1000, 1),
            )
        )

    def _store(self, path: Path, reply: _StoredReply) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        # Write then rename, so a crash never leaves a partial reply to replay.
        fd, partial = tempfile.mkstemp(dir=self._directory, suffix=".partial")
        with os.fdopen(fd, "w") as file:
            file.write(reply.model_dump_json())
        os.replace(partial, path)


class _Recorded(httpx2.AsyncByteStream):
    """Passes the reply through as it streams, then hands over the whole body."""

    def __init__(
        self, response: httpx2.Response, on_complete: Callable[[bytes], None]
    ) -> None:
        self._response = response
        self._on_complete = on_complete

    async def __aiter__(self) -> AsyncIterator[bytes]:
        chunks = []
        async for chunk in self._response.aiter_bytes():
            chunks.append(chunk)
            yield chunk
        self._on_complete(b"".join(chunks))

    async def aclose(self) -> None:
        await self._response.aclose()


def _key(request: httpx2.Request, body: bytes) -> str:
    digest = hashlib.sha256()
    for part in (
        request.method.encode(),
        request.url.raw_path,
        request.headers.get("anthropic-beta", "").encode(),
        body,
    ):
        # Length-prefixed, so no two different requests hash the same bytes.
        digest.update(len(part).to_bytes(8, "big"))
        digest.update(part)
    return digest.hexdigest()


def _is_complete(content_type: str, content: bytes) -> bool:
    # A stream can fail after its 200 (an overloaded error event, a dropped
    # connection), and replaying that would replay the failure.
    if not content_type.startswith(_SSE):
        return True
    return any(event["type"] == "message_stop" for event in _events(content))


def _model_and_usage(content_type: str, content: bytes) -> tuple[str, Usage]:
    # The reply's model, not the request's: parse_note's server-side fallback
    # can answer with another model.
    if not content_type.startswith(_SSE):
        message = json.loads(content)
        return message["model"], _usage(message["usage"])
    model = None
    usage: dict[str, Any] = {}
    for event in _events(content):
        if event["type"] == "message_start":
            model = event["message"]["model"]
            usage = dict(event["message"]["usage"])
        elif event["type"] == "message_delta":
            # message_delta counts are cumulative and omit fields that did not
            # change, so present ones overwrite, as the SDK's accumulator does.
            usage |= {k: v for k, v in event["usage"].items() if v is not None}
    if model is None:
        raise ValueError("the stream has no message_start event")
    return model, _usage(usage)


def _events(content: bytes) -> list[dict[str, Any]]:
    return [
        json.loads(line.removeprefix("data:"))
        for line in content.decode().splitlines()
        if line.startswith("data:")
    ]


def _usage(raw: dict[str, Any]) -> Usage:
    return Usage(
        input_tokens=raw.get("input_tokens") or 0,
        output_tokens=raw.get("output_tokens") or 0,
        cache_read_input_tokens=raw.get("cache_read_input_tokens") or 0,
        cache_creation_input_tokens=raw.get("cache_creation_input_tokens") or 0,
    )
