"""Per-spec trials collections, the `trials` alias, and a rerunnable setup."""

import datetime
import json
import logging
import time
from collections.abc import Mapping
from types import MappingProxyType

from pydantic import BaseModel, ConfigDict
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from trialmatch_agent.config import get_settings
from trialmatch_agent.encoders.embedding_spec import CURRENT_SPEC, EmbeddingSpec
from trialmatch_agent.qdrant.client import make_qdrant_client

logger = logging.getLogger(__name__)

ALIAS = "trials"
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

EMBEDDING_SPEC_KEY = "embedding_spec"


class IncompatibleCollectionError(RuntimeError):
    """The collection exists with a shape this code cannot use; fix it by hand."""


class AliasBlockedError(RuntimeError):
    """A real collection holds the alias name, so the alias cannot be created."""


class SetupResult(BaseModel):
    """What one ensure_collection run wrote; all false or empty means a no-op."""

    model_config = ConfigDict(frozen=True)

    collection: str
    created_collection: bool
    recorded_embedding_spec: bool
    created_indexes: tuple[str, ...]


def collection_name(spec: EmbeddingSpec) -> str:
    """The collection that holds vectors embedded under spec."""
    return f"{ALIAS}_{spec.short_hash}"


def ensure_collection(client: QdrantClient, spec: EmbeddingSpec) -> SetupResult:
    """Create what spec's collection lacks; never delete or recreate it."""
    name = collection_name(spec)
    created_collection = not client.collection_exists(name)
    if created_collection:
        client.create_collection(
            name,
            vectors_config={
                DENSE_VECTOR: qm.VectorParams(size=DENSE_SIZE, distance=DENSE_DISTANCE)
            },
            sparse_vectors_config={
                SPARSE_VECTOR: qm.SparseVectorParams(modifier=SPARSE_MODIFIER)
            },
            on_disk_payload=True,
        )

    info = client.get_collection(name)
    problems = _shape_problems(info, spec)
    if problems:
        raise IncompatibleCollectionError(
            f"collection {name!r} is incompatible: {'; '.join(problems)}"
        )

    recorded_embedding_spec = EMBEDDING_SPEC_KEY not in (info.config.metadata or {})
    if recorded_embedding_spec:
        client.update_collection(
            name, metadata={EMBEDDING_SPEC_KEY: spec.model_dump(mode="json")}
        )

    missing = tuple(f for f in PAYLOAD_INDEXES if f not in info.payload_schema)
    for field in missing:
        client.create_payload_index(name, field, PAYLOAD_INDEXES[field])
    return SetupResult(
        collection=name,
        created_collection=created_collection,
        recorded_embedding_spec=recorded_embedding_spec,
        created_indexes=missing,
    )


def check_alias_free(client: QdrantClient) -> None:
    """Raise AliasBlockedError if a real collection is named like the alias."""
    if any(c.name == ALIAS for c in client.get_collections().collections):
        raise AliasBlockedError(
            f"a collection named {ALIAS!r} exists, so the {ALIAS!r} alias cannot be "
            "created. Check what it holds and remove it by hand; this code "
            "never deletes a collection."
        )


def alias_target(client: QdrantClient) -> str | None:
    """The collection the alias points at, or None if there is no alias."""
    for alias in client.get_aliases().aliases:
        if alias.alias_name == ALIAS:
            return alias.collection_name
    return None


def last_refreshed(client: QdrantClient) -> datetime.datetime | None:
    """When the sync last saw a trial in the live collection; None if it is empty.

    Every run stamps each trial it fetches with its start time, so the newest
    stamp is the start of the last run that reached CT.gov.
    """
    points, _ = client.scroll(
        ALIAS,
        limit=1,
        order_by=qm.OrderBy(key="last_seen_at", direction=qm.Direction.DESC),
        with_payload=["last_seen_at"],
        with_vectors=False,
    )
    if not points or points[0].payload is None:
        return None
    return datetime.datetime.fromisoformat(points[0].payload["last_seen_at"])


def point_alias(client: QdrantClient, collection: str) -> bool:
    """Point the alias at collection in one atomic call; False if it already was."""
    current = alias_target(client)
    if current == collection:
        return False
    operations: list[qm.AliasOperations] = []
    if current is not None:
        operations.append(
            qm.DeleteAliasOperation(delete_alias=qm.DeleteAlias(alias_name=ALIAS))
        )
    operations.append(
        qm.CreateAliasOperation(
            create_alias=qm.CreateAlias(collection_name=collection, alias_name=ALIAS)
        )
    )
    client.update_collection_aliases(change_aliases_operations=operations)
    return True


def _shape_problems(info: qm.CollectionInfo, spec: EmbeddingSpec) -> list[str]:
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

    # Vectors from another spec would be silently mixed with ours.
    recorded = (info.config.metadata or {}).get(EMBEDDING_SPEC_KEY)
    wanted = spec.model_dump(mode="json")
    if recorded is not None and recorded != wanted:
        problems.append(
            f"vectors come from embedding spec {recorded}, this code has {wanted}"
        )
    return problems


def main() -> None:
    """Ensure the current spec's collection on the configured Qdrant; log changes."""
    # httpx logs every request URL at INFO, which would print the cluster URL.
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logger.setLevel(logging.INFO)
    started = time.perf_counter()
    client = make_qdrant_client(get_settings())
    try:
        result = ensure_collection(client, CURRENT_SPEC)
    finally:
        client.close()
    duration_ms = round((time.perf_counter() - started) * 1000)
    logger.info(
        json.dumps(
            {
                "step": "ensure_collection",
                **result.model_dump(mode="json"),
                "duration_ms": duration_ms,
            }
        )
    )


if __name__ == "__main__":
    main()
