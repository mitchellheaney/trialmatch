"""The TREC eval index: judged trials in a Qdrant that runs inside the eval job.

The eval Qdrant is a separate server, so it uses production's collection name
and `trials` alias, and the match pipeline searches it unchanged. The build
embeds and upserts with the production sync's code, then saves the collection
as one snapshot file; each eval run restores that file into a fresh server.
"""

import contextlib
import datetime
import itertools
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from collections.abc import Callable, Collection, Iterable, Iterator
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from trialmatch_agent.ctgov import TrialPage
from trialmatch_agent.encoders.embedding_spec import CURRENT_SPEC, EmbeddingSpec
from trialmatch_agent.encoders.protocols import DenseEncoder, SparseEncoder
from trialmatch_agent.evals.trec.files import (
    SNAPSHOT_PARTS,
    TRACKS,
    fetch,
    make_download_client,
)
from trialmatch_agent.evals.trec.snapshot import snapshot_pages
from trialmatch_agent.evals.trec.topics import Track, judged_nct_ids, load_track
from trialmatch_agent.models import Trial
from trialmatch_agent.qdrant.client import qdrant_retrying
from trialmatch_agent.qdrant.collection import (
    ALIAS,
    DENSE_VECTOR,
    alias_target,
    check_alias_free,
    collection_name,
    ensure_collection,
    point_alias,
)
from trialmatch_agent.qdrant.points import TrialPoint, point_id
from trialmatch_agent.sync import BATCH_SIZE, upsert_batch

_READY_TIMEOUT_SECONDS = 60.0
_GREEN_TIMEOUT_SECONDS = 30 * 60.0
_STOP_TIMEOUT_SECONDS = 30.0
# Snapshot create and recover move the whole collection in one request.
_CLIENT_TIMEOUT_SECONDS = 600
_MAX_MISSING_SHOWN = 20

# Subfolders of the eval directory (the Modal Volume): pinned TREC files,
# the snapshot zips, and one Qdrant snapshot per embedding spec.
TREC_DIR = "trec"
SNAPSHOT_DIR = "snapshot"
QDRANT_DIR = "qdrant"


class EvalIndexSummary(BaseModel):
    """What one eval index build did, logged as one JSON line."""

    model_config = ConfigDict(frozen=True)

    collection: str
    indexed: int
    skipped: int
    # Judged trials the snapshot never yielded: their judgments are unreachable.
    missing_judged: int
    missing_judged_sample: list[str]
    duration_ms: int


def snapshot_file(directory: Path, spec: EmbeddingSpec = CURRENT_SPEC) -> Path:
    """Where spec's eval index snapshot lives; a new spec gets a new file."""
    return directory / f"{collection_name(spec)}.snapshot"


@contextlib.contextmanager
def local_qdrant(
    binary: Path, storage_dir: Path, snapshots_dir: Path
) -> Iterator[QdrantClient]:
    """Run the Qdrant binary on free localhost ports until the block exits."""
    http_port, grpc_port = _free_ports(2)
    env = os.environ | {
        "QDRANT__SERVICE__HOST": "127.0.0.1",
        "QDRANT__SERVICE__HTTP_PORT": str(http_port),
        "QDRANT__SERVICE__GRPC_PORT": str(grpc_port),
        "QDRANT__STORAGE__STORAGE_PATH": str(storage_dir),
        "QDRANT__STORAGE__SNAPSHOTS_PATH": str(snapshots_dir),
        "QDRANT__TELEMETRY_DISABLED": "true",
        "QDRANT__LOG_LEVEL": "WARN",
    }
    storage_dir.mkdir(parents=True, exist_ok=True)
    snapshots_dir.mkdir(parents=True, exist_ok=True)
    # cwd is where Qdrant writes its .qdrant-initialized marker.
    process = subprocess.Popen([str(binary)], env=env, cwd=storage_dir)
    url = f"http://127.0.0.1:{http_port}"
    try:
        _wait_until_ready(process, url)
        client = QdrantClient(url=url, timeout=_CLIENT_TIMEOUT_SECONDS)
        try:
            yield client
        finally:
            client.close()
    finally:
        process.terminate()
        try:
            process.wait(timeout=_STOP_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def build_eval_index(
    qdrant: QdrantClient,
    pages: Iterable[TrialPage],
    wanted: Collection[str],
    *,
    dense: DenseEncoder,
    sparse: SparseEncoder,
    spec: EmbeddingSpec = CURRENT_SPEC,
    batch_size: int = BATCH_SIZE,
    now: Callable[[], datetime.datetime] = lambda: datetime.datetime.now(datetime.UTC),
) -> EvalIndexSummary:
    """Embed and upsert every trial in pages, then point the alias at them."""
    started = time.perf_counter()
    retrying = qdrant_retrying()
    retrying(check_alias_free, qdrant)
    collection = retrying(ensure_collection, qdrant, spec).collection
    built_at = now()

    found: set[str] = set()
    skipped = 0

    def trials() -> Iterator[Trial]:
        nonlocal skipped
        for page in pages:
            skipped += page.skipped
            for trial in page.trials:
                found.add(trial.nct_id)
                yield trial

    for batch in itertools.batched(trials(), batch_size, strict=False):
        upsert_batch(qdrant, retrying, collection, batch, dense, sparse, built_at)
    retrying(point_alias, qdrant, collection)

    missing = sorted(set(wanted) - found)
    return EvalIndexSummary(
        collection=collection,
        indexed=len(found),
        skipped=skipped,
        missing_judged=len(missing),
        missing_judged_sample=missing[:_MAX_MISSING_SHOWN],
        duration_ms=round((time.perf_counter() - started) * 1000),
    )


def save_snapshot(
    qdrant: QdrantClient, collection: str, snapshots_dir: Path, destination: Path
) -> int:
    """Snapshot the collection, once fully indexed, to destination; its size."""
    _wait_until_green(qdrant, collection)
    snapshot = qdrant.create_snapshot(collection, wait=True)
    if snapshot is None:
        raise RuntimeError(f"Qdrant returned no snapshot for {collection!r}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Copy then rename, so a crash never leaves a partial file under the
    # final name; the rename stays on one filesystem, the copy may not.
    partial = destination.with_name(f"{destination.name}.partial")
    shutil.copyfile(snapshots_dir / collection / snapshot.name, partial)
    os.replace(partial, destination)
    return destination.stat().st_size


def restore_snapshot(
    qdrant: QdrantClient, source: Path, snapshots_dir: Path, collection: str
) -> None:
    """Recover collection from the snapshot file and point the alias at it."""
    # Qdrant recovers file:// snapshots only from inside its snapshots_path.
    local = snapshots_dir / source.name
    shutil.copyfile(source, local)
    qdrant.recover_snapshot(collection, location=local.as_uri(), wait=True)
    local.unlink()
    point_alias(qdrant, collection)


@contextlib.contextmanager
def serve_eval_index(
    binary: Path, snapshot_dir: Path, workdir: Path, spec: EmbeddingSpec = CURRENT_SPEC
) -> Iterator[QdrantClient]:
    """A fresh local Qdrant serving spec's eval index under the `trials` alias."""
    snapshots_dir = workdir / "snapshots"
    with local_qdrant(binary, workdir / "storage", snapshots_dir) as qdrant:
        restore_snapshot(
            qdrant,
            snapshot_file(snapshot_dir, spec),
            snapshots_dir,
            collection_name(spec),
        )
        yield qdrant


def _free_ports(count: int) -> list[int]:
    # Hold every socket open until all are bound, so no two ports repeat.
    with contextlib.ExitStack() as stack:
        sockets = [stack.enter_context(socket.socket()) for _ in range(count)]
        for sock in sockets:
            sock.bind(("127.0.0.1", 0))
        return [sock.getsockname()[1] for sock in sockets]


def _wait_until_ready(process: subprocess.Popen[bytes], url: str) -> None:
    deadline = time.monotonic() + _READY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"qdrant exited with code {process.returncode}")
        try:
            if httpx.get(f"{url}/readyz", timeout=1.0).is_success:
                return
        except httpx.TransportError:
            pass
        time.sleep(0.2)
    raise TimeoutError(f"qdrant not ready after {_READY_TIMEOUT_SECONDS:.0f}s")


def _wait_until_green(qdrant: QdrantClient, collection: str) -> None:
    # A snapshot taken mid-optimization would make every restore re-index.
    deadline = time.monotonic() + _GREEN_TIMEOUT_SECONDS
    while qdrant.get_collection(collection).status != qm.CollectionStatus.GREEN:
        if time.monotonic() > deadline:
            raise TimeoutError(f"{collection!r} not optimized after the deadline")
        time.sleep(2)


def download_inputs(eval_dir: Path) -> tuple[list[Track], list[Path]]:
    """Both TREC years and the snapshot zips under eval_dir, fetching what's missing."""
    with make_download_client() as client:
        tracks = [load_track(year, eval_dir / TREC_DIR, client) for year in TRACKS]
        parts = [
            fetch(part, eval_dir / SNAPSHOT_DIR, client) for part in SNAPSHOT_PARTS
        ]
    return tracks, parts


def build_and_save(
    eval_dir: Path,
    tracks: Iterable[Track],
    parts: Iterable[Path],
    *,
    binary: Path,
    dense: DenseEncoder,
    sparse: SparseEncoder,
) -> None:
    """Build the eval index in a throwaway local Qdrant and save its snapshot."""
    wanted = judged_nct_ids(j for track in tracks for j in track.judgments)
    with tempfile.TemporaryDirectory() as workdir:
        snapshots_dir = Path(workdir) / "snapshots"
        with local_qdrant(binary, Path(workdir) / "storage", snapshots_dir) as qdrant:
            summary = build_eval_index(
                qdrant,
                snapshot_pages(parts, wanted),
                wanted,
                dense=dense,
                sparse=sparse,
            )
            started = time.perf_counter()
            size = save_snapshot(
                qdrant,
                summary.collection,
                snapshots_dir,
                snapshot_file(eval_dir / QDRANT_DIR),
            )
    _log(
        "build_eval_index",
        **summary.model_dump(mode="json"),
        snapshot_bytes=size,
        snapshot_ms=round((time.perf_counter() - started) * 1000),
    )


def check_eval_index(eval_dir: Path, *, binary: Path, dense: DenseEncoder) -> None:
    """Restore the saved index into a fresh Qdrant and log proof that it works.

    The proof: point count, alias target, a payload that parses, a no-op
    setup (so the shape matches production), and the top 10 trials for 2021
    topic 1 by its note's dense vector, with the grade TREC gave each.
    """
    with make_download_client() as client:
        track = load_track(2021, eval_dir / TREC_DIR, client)
    topic = track.topics[0]
    grades = {
        j.nct_id: j.grade.name for j in track.judgments if j.topic == topic.number
    }

    started = time.perf_counter()
    with (
        tempfile.TemporaryDirectory() as workdir,
        serve_eval_index(binary, eval_dir / QDRANT_DIR, Path(workdir)) as qdrant,
    ):
        restore_ms = round((time.perf_counter() - started) * 1000)
        collection = collection_name(CURRENT_SPEC)
        setup = ensure_collection(qdrant, CURRENT_SPEC)
        [record] = qdrant.retrieve(collection, [point_id(_SAMPLE_NCT_ID)])
        sample = TrialPoint.model_validate(record.payload)
        # MedCPT reads only the note's first 64 tokens; enough for a smoke check.
        [vector] = dense.embed_queries([topic.note])
        hits = qdrant.query_points(
            ALIAS,
            query=vector,
            using=DENSE_VECTOR,
            limit=10,
            with_payload=["nct_id", "title"],
        ).points
        _log(
            "check_eval_index",
            restore_ms=restore_ms,
            points=qdrant.count(collection, exact=True).count,
            alias_target=alias_target(qdrant),
            setup_was_no_op=not (
                setup.created_collection
                or setup.recorded_embedding_spec
                or setup.created_indexes
            ),
            sample=sample.model_dump(
                mode="json", include={"nct_id", "title", "status", "min_age_years"}
            ),
            topic=f"{track.year}-{topic.number}",
            top_10=[
                {
                    "nct_id": (nct_id := (hit.payload or {})["nct_id"]),
                    "score": round(hit.score, 4),
                    "title": (hit.payload or {})["title"],
                    "grade": grades.get(nct_id, "not judged for this topic"),
                }
                for hit in hits
            ],
        )


_SAMPLE_NCT_ID = "NCT00002814"


def _log(step: str, **fields: object) -> None:
    print(json.dumps({"step": step, **fields}))
