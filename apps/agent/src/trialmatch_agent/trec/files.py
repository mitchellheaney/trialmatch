"""The TREC Clinical Trials files, pinned by sha256, and an idempotent download."""

import hashlib
import logging
import os
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Annotated

import httpx
from pydantic import BaseModel, ConfigDict, StringConstraints
from tenacity import (
    Retrying,
    before_sleep_log,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from trialmatch_agent import __version__

logger = logging.getLogger(__name__)

Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]

_CHUNK_BYTES = 1024 * 1024
_MAX_ATTEMPTS = 5


class PinnedFile(BaseModel):
    """A file we download, and the sha256 its bytes must have."""

    model_config = ConfigDict(frozen=True)

    name: str
    url: str
    sha256: Sha256


class TrackFiles(BaseModel):
    """One TREC year's patient notes (topics) and answer key (qrels)."""

    model_config = ConfigDict(frozen=True)

    topics: PinnedFile
    qrels: PinnedFile


class ChecksumMismatchError(RuntimeError):
    """A download's bytes do not hash to the pinned sha256."""


_TREC = "https://trec.nist.gov/data/trials"

TRACKS: Mapping[int, TrackFiles] = MappingProxyType(
    {
        2021: TrackFiles(
            topics=PinnedFile(
                name="topics2021.xml",
                url=f"{_TREC}/topics2021.xml",
                sha256="94bda921ce7c40a0353f251abb2ea938c77331759a9f83a36abd145ab5840aca",
            ),
            qrels=PinnedFile(
                name="qrels2021.txt",
                url=f"{_TREC}/qrels2021.txt",
                sha256="ba7a2cddc90285e75cd76adcd483394a6c9bacf7017113222058ba6537e6d8ac",
            ),
        ),
        2022: TrackFiles(
            topics=PinnedFile(
                name="topics2022.xml",
                url=f"{_TREC}/topics2022.xml",
                sha256="c5d37709ba14f6cb341b0bea35a7f43bd1cf93647f939659667975229a7abe91",
            ),
            qrels=PinnedFile(
                name="qrels2022.txt",
                url=f"{_TREC}/qrels2022.txt",
                sha256="e569a531489e03f7b1fab03fe169c8ea66f4a59e8180fa9858b1a6e4bdcb0c5c",
            ),
        ),
    }
)

# The ClinicalTrials.gov snapshot both the 2021 and 2022 tracks were judged on.
_SNAPSHOT_SHA256 = (
    "4caa9579290adaa974efae6f5be170c8964c0fb5d110c1bdb935b331d0bf3ec2",
    "6f4800b0c9e57af5bcef039c2d0661b2c5e844bb5025f959d7a940c03c2d902d",
    "1190a5bd629d011dc7011b42b92f94cb7ec0ec21522bafb7701aaee826a42fce",
    "d10ecad6993dea01e9f581e0104cdff6cd8120d0bc851de87d088cf799a7dd98",
    "17c773184de8fea9cfcac5cd0cca45c816f4c4ac7568d35d7b0873f63bfc1602",
)
SNAPSHOT_PARTS = tuple(
    PinnedFile(
        name=f"ClinicalTrials.2021-04-27.part{part}.zip",
        url=f"https://www.trec-cds.org/2021_data/ClinicalTrials.2021-04-27.part{part}.zip",
        sha256=sha256,
    )
    for part, sha256 in enumerate(_SNAPSHOT_SHA256, start=1)
)


def make_download_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    """An httpx client for the TREC hosts with a timeout and a generic User-Agent."""
    return httpx.Client(
        timeout=60.0,
        follow_redirects=True,
        headers={"User-Agent": f"trialmatch-agent/{__version__}"},
        transport=transport,
    )


def fetch(
    file: PinnedFile,
    directory: Path,
    client: httpx.Client,
    *,
    sleep: Callable[[float], None] = time.sleep,
) -> Path:
    """The path of file in directory, downloading it only if absent or wrong.

    Raises ChecksumMismatchError, leaving nothing behind, if the download
    does not match the pin.
    """
    path = directory / file.name
    if path.exists() and _sha256(path) == file.sha256:
        return path
    directory.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{file.name}.partial")
    try:
        actual = Retrying(
            retry=retry_if_exception(_is_retryable_error),
            wait=wait_exponential_jitter(initial=1, max=30),
            stop=stop_after_attempt(_MAX_ATTEMPTS),
            sleep=sleep,
            before_sleep=before_sleep_log(logger, logging.WARNING),
            reraise=True,
        )(_download, client, file.url, partial)
        if actual != file.sha256:
            raise ChecksumMismatchError(
                f"{file.url} has sha256 {actual}, pinned {file.sha256}"
            )
        os.replace(partial, path)
    finally:
        partial.unlink(missing_ok=True)
    return path


def _download(client: httpx.Client, url: str, destination: Path) -> str:
    digest = hashlib.sha256()
    with client.stream("GET", url) as response, destination.open("wb") as out:
        response.raise_for_status()
        for chunk in response.iter_bytes(_CHUNK_BYTES):
            digest.update(chunk)
            out.write(chunk)
    return digest.hexdigest()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(_CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def _is_retryable_error(error: BaseException) -> bool:
    if isinstance(error, httpx.HTTPStatusError):
        code = error.response.status_code
        return code == 429 or code >= 500
    return isinstance(error, httpx.TransportError)
