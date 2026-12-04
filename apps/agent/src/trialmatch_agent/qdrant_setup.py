"""Create the Qdrant collection `trials` and its payload indexes, idempotently."""

import datetime
import json
import logging
import time
import uuid
from collections.abc import Mapping
from types import MappingProxyType

from pydantic import BaseModel, ConfigDict
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from trialmatch_agent.config import Settings, get_settings
from trialmatch_agent.models import Trial

logger = logging.getLogger(__name__)

COLLECTION = "trials"
DENSE_VECTOR = "dense"
DENSE_SIZE = 768
DENSE_DISTANCE = qm.Distance.COSINE
SPARSE_VECTOR = "bm25"
SPARSE_MODIFIER = qm.Modifier.IDF

PAYLOAD_INDEXES: Mapping[str, qm.PayloadSchemaType] = MappingProxyType(
    {
        "min_age_years": qm.PayloadSchemaType.FLOAT,
        "max_age_years": qm.PayloadSchemaType.FLOAT,
        "sex": qm.PayloadSchemaType.KEYWORD,
        "nct_id": qm.PayloadSchemaType.KEYWORD,
        "last_seen_at": qm.PayloadSchemaType.DATETIME,
    }
)


class IncompatibleCollectionError(RuntimeError):
    """The collection exists with a shape this code cannot use; fix it by hand."""


class SetupResult(BaseModel):
    """What one ensure_collection run created; both empty means it was a no-op."""

    model_config = ConfigDict(frozen=True)

    created_collection: bool
    created_indexes: tuple[str, ...]


def point_id(nct_id: str) -> uuid.UUID:
    """The stable Qdrant point ID for a trial, since Qdrant rejects string IDs."""
    return uuid.uuid5(uuid.NAMESPACE_URL, nct_id)


def trial_payload(trial: Trial, last_seen_at: datetime.datetime) -> dict[str, object]:
    """A trial's point payload: its fields, content_hash and a UTC last_seen_at."""
    if last_seen_at.utcoffset() is None:
        raise ValueError("last_seen_at must be timezone-aware")
    seen = last_seen_at.astimezone(datetime.UTC).isoformat()
    return trial.model_dump(mode="json") | {"last_seen_at": seen}


def make_qdrant_client(settings: Settings) -> QdrantClient:
    """A Qdrant client for the configured URL, with a request timeout."""
    api_key = settings.qdrant_api_key
    return QdrantClient(
        url=str(settings.qdrant_url),
        api_key=api_key.get_secret_value() if api_key else None,
        timeout=30,
    )


def ensure_collection(client: QdrantClient) -> SetupResult:
    """Create whatever part of the collection is missing; never delete or recreate."""
    created_collection = not client.collection_exists(COLLECTION)
    if created_collection:
        client.create_collection(
            COLLECTION,
            vectors_config={
                DENSE_VECTOR: qm.VectorParams(size=DENSE_SIZE, distance=DENSE_DISTANCE)
            },
            sparse_vectors_config={
                SPARSE_VECTOR: qm.SparseVectorParams(modifier=SPARSE_MODIFIER)
            },
            on_disk_payload=True,
        )

    info = client.get_collection(COLLECTION)
    problems = _shape_problems(info)
    if problems:
        raise IncompatibleCollectionError(
            f"collection {COLLECTION!r} is incompatible: {'; '.join(problems)}"
        )

    missing = tuple(f for f in PAYLOAD_INDEXES if f not in info.payload_schema)
    for field in missing:
        client.create_payload_index(COLLECTION, field, PAYLOAD_INDEXES[field])
    return SetupResult(created_collection=created_collection, created_indexes=missing)


def _shape_problems(info: qm.CollectionInfo) -> list[str]:
    params = info.config.params
    problems = []

    vectors = params.vectors if isinstance(params.vectors, dict) else {}
    dense = vectors.get(DENSE_VECTOR)
    if dense is None:
        problems.append(f"no dense vector {DENSE_VECTOR!r}")
    elif (dense.size, dense.distance) != (DENSE_SIZE, DENSE_DISTANCE):
        problems.append(
            f"dense vector {DENSE_VECTOR!r} is {dense.size}/{dense.distance}, "
            f"want {DENSE_SIZE}/{DENSE_DISTANCE}"
        )

    sparse = (params.sparse_vectors or {}).get(SPARSE_VECTOR)
    if sparse is None:
        problems.append(f"no sparse vector {SPARSE_VECTOR!r}")
    elif sparse.modifier != SPARSE_MODIFIER:
        problems.append(
            f"sparse vector {SPARSE_VECTOR!r} has modifier {sparse.modifier}, "
            f"want {SPARSE_MODIFIER}"
        )

    for field, index in info.payload_schema.items():
        want = PAYLOAD_INDEXES.get(field)
        if want is not None and index.data_type != want:
            problems.append(f"index {field!r} is {index.data_type}, want {want}")
    return problems


def main() -> None:
    """Ensure the collection on the configured Qdrant and log what changed."""
    # httpx logs every request URL at INFO, which would print the cluster URL.
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logger.setLevel(logging.INFO)
    started = time.perf_counter()
    client = make_qdrant_client(get_settings())
    try:
        result = ensure_collection(client)
    finally:
        client.close()
    duration_ms = round((time.perf_counter() - started) * 1000)
    logger.info(
        json.dumps(
            {
                "step": "qdrant_setup",
                "collection": COLLECTION,
                **result.model_dump(mode="json"),
                "duration_ms": duration_ms,
            }
        )
    )


if __name__ == "__main__":
    main()
