"""The shape of the `trials` collection, and a rerunnable setup that creates it."""

import json
import logging
import time
from collections.abc import Mapping
from types import MappingProxyType

from pydantic import BaseModel, ConfigDict
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from trialmatch_agent.config import get_settings
from trialmatch_agent.encoders.pinned_models import INDEX_MODELS
from trialmatch_agent.qdrant.client import make_qdrant_client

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

MODEL_REVISIONS_KEY = "model_revisions"
MODEL_REVISIONS: Mapping[str, str] = MappingProxyType(
    {model.repo_id: model.revision for model in INDEX_MODELS}
)


class IncompatibleCollectionError(RuntimeError):
    """The collection exists with a shape this code cannot use; fix it by hand."""


class SetupResult(BaseModel):
    """What one ensure_collection run wrote; all false or empty means a no-op."""

    model_config = ConfigDict(frozen=True)

    created_collection: bool
    recorded_model_revisions: bool
    created_indexes: tuple[str, ...]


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

    recorded_model_revisions = MODEL_REVISIONS_KEY not in (info.config.metadata or {})
    if recorded_model_revisions:
        client.update_collection(
            COLLECTION, metadata={MODEL_REVISIONS_KEY: dict(MODEL_REVISIONS)}
        )

    missing = tuple(f for f in PAYLOAD_INDEXES if f not in info.payload_schema)
    for field in missing:
        client.create_payload_index(COLLECTION, field, PAYLOAD_INDEXES[field])
    return SetupResult(
        created_collection=created_collection,
        recorded_model_revisions=recorded_model_revisions,
        created_indexes=missing,
    )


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

    # Vectors from another model revision would be silently mixed with ours.
    recorded = (info.config.metadata or {}).get(MODEL_REVISIONS_KEY)
    if recorded is not None and recorded != MODEL_REVISIONS:
        problems.append(
            f"vectors come from model revisions {recorded}, "
            f"this code pins {dict(MODEL_REVISIONS)}"
        )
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
                "step": "ensure_collection",
                "collection": COLLECTION,
                **result.model_dump(mode="json"),
                "duration_ms": duration_ms,
            }
        )
    )


if __name__ == "__main__":
    main()
