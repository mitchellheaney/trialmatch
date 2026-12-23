"""The index job: fill the current spec's collection from CT.gov and keep it in sync.

The first run against an empty collection is the backfill. Every later run
embeds only new or changed trials, refreshes the rest, deletes trials that
stopped recruiting, and moves the `trials` alias once the collection is
complete.
"""

import datetime
import itertools
import json
import logging
import time
import uuid
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Sequence

import httpx
from pydantic import BaseModel, ConfigDict
from qdrant_client import QdrantClient
from qdrant_client import models as qm
from tenacity import Retrying

from trialmatch_agent.config import get_settings
from trialmatch_agent.ctgov import TrialPage, fetch_recruiting_trials, make_ctgov_client
from trialmatch_agent.encoders.bm25 import pinned_bm25
from trialmatch_agent.encoders.embedding_spec import CURRENT_SPEC, EmbeddingSpec
from trialmatch_agent.encoders.protocols import DenseEncoder, SparseEncoder
from trialmatch_agent.encoders.trial_text import TrialText
from trialmatch_agent.models import Trial
from trialmatch_agent.qdrant.client import make_qdrant_client, qdrant_retrying
from trialmatch_agent.qdrant.collection import (
    DENSE_VECTOR,
    SPARSE_VECTOR,
    check_alias_free,
    ensure_collection,
    point_alias,
)
from trialmatch_agent.qdrant.points import TrialPoint, point_id

logger = logging.getLogger(__name__)

# A run that fetched less than this share of CT.gov's totalCount is incomplete:
# it neither deletes unseen trials nor puts its collection live.
COMPLETE_FETCH_SHARE = 0.95
BATCH_SIZE = 256


class SyncSummary(BaseModel):
    """What one sync run did, logged as one JSON line."""

    model_config = ConfigDict(frozen=True)

    run_id: uuid.UUID
    collection: str
    alias_moved: bool
    total_count: int
    fetched: int
    new: int
    updated: int
    unchanged: int
    deleted: int
    sweep_skipped: bool
    duration_ms: int


def _utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


def sync(
    qdrant: QdrantClient,
    ctgov: httpx.Client,
    *,
    dense: DenseEncoder,
    sparse: SparseEncoder,
    spec: EmbeddingSpec = CURRENT_SPEC,
    now: Callable[[], datetime.datetime] = _utc_now,
    batch_size: int = BATCH_SIZE,
    sleep: Callable[[float], None] = time.sleep,
) -> SyncSummary:
    """Sync spec's collection with CT.gov's recruiting trials; safe to rerun."""
    started = time.perf_counter()
    run_id = uuid.uuid4()
    # Retrying is safe because every write is idempotent: point IDs come from
    # the NCT ID, a payload overwrite writes the same values again, and the
    # sweep deletes by filter. Setup and the alias move read state first.
    retrying = qdrant_retrying(sleep)

    retrying(check_alias_free, qdrant)
    collection = retrying(ensure_collection, qdrant, spec).collection
    run_started = now()

    total_count, pages = fetch_recruiting_trials(ctgov, sleep=sleep)
    seen: set[str] = set()
    counts = Counter[str]()
    trials = _unseen_trials(pages, seen)
    for batch in itertools.batched(trials, batch_size, strict=False):
        counts.update(
            upsert_batch(
                qdrant, retrying, collection, batch, dense, sparse, run_started
            )
        )
    fetched = len(seen)

    # A fetch of nothing is never complete: it would delete every trial.
    complete = fetched > 0 and fetched >= COMPLETE_FETCH_SHARE * total_count
    deleted = 0
    alias_moved = False
    if complete:
        stale = qm.Filter(
            must=qm.FieldCondition(
                key="last_seen_at", range=qm.DatetimeRange(lt=run_started)
            )
        )
        deleted = retrying(
            qdrant.count, collection, count_filter=stale, exact=True
        ).count
        if deleted:
            retrying(
                qdrant.delete,
                collection,
                points_selector=qm.FilterSelector(filter=stale),
            )
        alias_moved = retrying(point_alias, qdrant, collection)
    else:
        logger.error(
            json.dumps(
                {
                    "run_id": str(run_id),
                    "step": "sync",
                    "error": "short fetch: skipped the sweep and the alias move",
                    "total_count": total_count,
                    "fetched": fetched,
                }
            )
        )

    summary = SyncSummary(
        run_id=run_id,
        collection=collection,
        alias_moved=alias_moved,
        total_count=total_count,
        fetched=fetched,
        new=counts["new"],
        updated=counts["updated"],
        unchanged=counts["unchanged"],
        deleted=deleted,
        sweep_skipped=not complete,
        duration_ms=round((time.perf_counter() - started) * 1000),
    )
    logger.info(json.dumps({"step": "sync", **summary.model_dump(mode="json")}))
    return summary


def _unseen_trials(pages: Iterable[TrialPage], seen: set[str]) -> Iterator[Trial]:
    # Pages can shift while we paginate, so a trial can appear on two of them.
    for page in pages:
        for trial in page.trials:
            if trial.nct_id not in seen:
                seen.add(trial.nct_id)
                yield trial


def upsert_batch(
    qdrant: QdrantClient,
    retrying: Retrying,
    collection: str,
    batch: Sequence[Trial],
    dense: DenseEncoder,
    sparse: SparseEncoder,
    run_started: datetime.datetime,
) -> Counter[str]:
    """Embed new or changed trials and upsert them; refresh the rest's payloads.

    Returns how many trials were new, updated and unchanged.
    """
    records = retrying(
        qdrant.retrieve,
        collection,
        [point_id(trial.nct_id) for trial in batch],
        with_payload=["content_hash"],
        with_vectors=False,
    )
    stored_hashes = {
        str(record.id): (record.payload or {}).get("content_hash") for record in records
    }

    new: list[Trial] = []
    changed: list[Trial] = []
    unchanged: list[Trial] = []
    for trial in batch:
        key = str(point_id(trial.nct_id))
        if key not in stored_hashes:
            new.append(trial)
        elif stored_hashes[key] != trial.content_hash:
            changed.append(trial)
        else:
            unchanged.append(trial)

    to_embed = new + changed

    if to_embed:
        texts = [TrialText.from_trial(trial) for trial in to_embed]
        points = [
            qm.PointStruct(
                id=point_id(trial.nct_id),
                vector={DENSE_VECTOR: dense_vector, SPARSE_VECTOR: sparse_vector},
                payload=_payload(trial, run_started),
            )
            for trial, dense_vector, sparse_vector in zip(
                to_embed,
                dense.embed_trials(texts),
                sparse.embed_trials(texts),
                strict=True,
            )
        ]
        retrying(qdrant.upsert, collection, points)

    if unchanged:
        # The full payload, not just last_seen_at: status and last_updated are
        # left out of content_hash, so they can change without a re-embed.
        # Overwrite, not set: set_payload merges and drops keys whose new value
        # is null (an open age limit), so the payload would no longer parse.
        operations = [
            qm.OverwritePayloadOperation(
                overwrite_payload=qm.SetPayload(
                    payload=_payload(trial, run_started),
                    points=[point_id(trial.nct_id)],
                )
            )
            for trial in unchanged
        ]
        retrying(qdrant.batch_update_points, collection, operations)

    return Counter(new=len(new), updated=len(changed), unchanged=len(unchanged))


def _payload(trial: Trial, run_started: datetime.datetime) -> dict[str, object]:
    return TrialPoint.from_trial(trial, run_started).model_dump(mode="json")


def main(dense: DenseEncoder) -> SyncSummary:
    """Run one sync of the current spec against the configured Qdrant and CT.gov."""
    # httpx logs every request URL at INFO, which would print the cluster URL.
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logger.setLevel(logging.INFO)
    qdrant = make_qdrant_client(get_settings())
    try:
        with make_ctgov_client() as ctgov:
            return sync(qdrant, ctgov, dense=dense, sparse=pinned_bm25())
    finally:
        qdrant.close()
