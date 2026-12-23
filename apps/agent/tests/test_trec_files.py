import hashlib
from pathlib import Path

import httpx
import pytest

from trialmatch_agent.evals.trec.files import (
    ChecksumMismatchError,
    PinnedFile,
    fetch,
    make_download_client,
)

BODY = b"1 0 NCT00000102 2\n"
PINNED = PinnedFile(
    name="qrels.txt",
    url="https://example.test/qrels.txt",
    sha256=hashlib.sha256(BODY).hexdigest(),
)


class FakeHost:
    def __init__(self, *bodies: bytes | int) -> None:
        self.bodies = list(bodies)
        self.requests = 0
        self.client = make_download_client(httpx.MockTransport(self._handle))

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests += 1
        body = self.bodies.pop(0)
        if isinstance(body, int):
            return httpx.Response(body)
        return httpx.Response(200, content=body)


def test_download_matching_the_pin_is_saved(tmp_path: Path) -> None:
    host = FakeHost(BODY)

    path = fetch(PINNED, tmp_path / "trec", host.client)

    assert path == tmp_path / "trec" / "qrels.txt"
    assert path.read_bytes() == BODY
    assert [p.name for p in path.parent.iterdir()] == ["qrels.txt"]


def test_download_not_matching_the_pin_raises_and_leaves_nothing(
    tmp_path: Path,
) -> None:
    host = FakeHost(b"tampered\n")

    with pytest.raises(ChecksumMismatchError):
        fetch(PINNED, tmp_path, host.client)

    assert list(tmp_path.iterdir()) == []


def test_file_already_matching_the_pin_is_not_downloaded(tmp_path: Path) -> None:
    (tmp_path / "qrels.txt").write_bytes(BODY)
    host = FakeHost()

    assert fetch(PINNED, tmp_path, host.client).read_bytes() == BODY
    assert host.requests == 0


def test_stale_file_is_replaced(tmp_path: Path) -> None:
    (tmp_path / "qrels.txt").write_bytes(b"an older answer key\n")
    host = FakeHost(BODY)

    assert fetch(PINNED, tmp_path, host.client).read_bytes() == BODY


def test_server_error_is_retried(tmp_path: Path) -> None:
    host = FakeHost(503, BODY)
    sleeps: list[float] = []

    path = fetch(PINNED, tmp_path, host.client, sleep=sleeps.append)

    assert path.read_bytes() == BODY
    assert len(sleeps) == 1
    assert host.requests == 2
