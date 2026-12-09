import datetime
from typing import Any

import pytest
from pydantic import ValidationError
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from trialmatch_agent.encoders.embedding_spec import CURRENT_SPEC
from trialmatch_agent.models import Trial, TrialSex
from trialmatch_agent.qdrant.collection import (
    ALIAS,
    PAYLOAD_INDEXES,
    AliasBlockedError,
    IncompatibleCollectionError,
    alias_target,
    check_alias_free,
    collection_name,
    ensure_collection,
    point_alias,
)
from trialmatch_agent.qdrant.points import TrialPoint, point_id

RUN_STARTED = datetime.datetime(2026, 12, 4, 3, 0, tzinfo=datetime.UTC)
SPEC = CURRENT_SPEC
COLLECTION = collection_name(SPEC)
OTHER_SPEC = SPEC.model_copy(update={"text_recipe_version": 99})


def make_trial(nct_id: str = "NCT01234567") -> Trial:
    return Trial(
        nct_id=nct_id,
        title="Metformin in early breast cancer",
        conditions=["Breast Cancer"],
        interventions=["Metformin"],
        summary="A randomised trial of metformin.",
        eligibility_text="Inclusion Criteria:\n* Age 18 or over",
        min_age_years=18.0,
        max_age_years=None,
        sex=TrialSex.FEMALE,
        status="RECRUITING",
        last_updated=datetime.date(2026, 1, 15),
    )


def metadata(client: QdrantClient) -> dict[str, Any] | None:
    return client.get_collection(COLLECTION).config.metadata


def index_types(client: QdrantClient) -> dict[str, qm.PayloadSchemaType | None]:
    schema = client.get_collection(COLLECTION).payload_schema
    return {field: info.data_type for field, info in schema.items()}


def create_collection_by_hand(client: QdrantClient, **overrides: Any) -> None:
    config: dict[str, Any] = {
        "vectors_config": {
            "dense": qm.VectorParams(size=768, distance=qm.Distance.COSINE)
        },
        "sparse_vectors_config": {
            "bm25": qm.SparseVectorParams(modifier=qm.Modifier.IDF)
        },
    }
    client.create_collection(COLLECTION, **(config | overrides))


def test_first_run_creates_the_collection_and_every_index(
    client: QdrantClient,
) -> None:
    result = ensure_collection(client, SPEC)

    assert result.collection == f"trials_{SPEC.short_hash}"
    assert result.created_collection
    assert result.recorded_embedding_spec
    assert set(result.created_indexes) == set(PAYLOAD_INDEXES)
    assert metadata(client) == {"embedding_spec": SPEC.model_dump(mode="json")}
    params = client.get_collection(COLLECTION).config.params
    assert isinstance(params.vectors, dict)
    assert params.vectors["dense"].size == 768
    assert params.vectors["dense"].distance == qm.Distance.COSINE
    assert params.sparse_vectors is not None
    assert params.sparse_vectors["bm25"].modifier == qm.Modifier.IDF
    assert params.on_disk_payload is True
    assert index_types(client) == {
        "min_age_years": qm.PayloadSchemaType.FLOAT,
        "max_age_years": qm.PayloadSchemaType.FLOAT,
        "sex": qm.PayloadSchemaType.KEYWORD,
        "nct_id": qm.PayloadSchemaType.KEYWORD,
        "last_seen_at": qm.PayloadSchemaType.DATETIME,
    }


def test_second_run_is_a_no_op(client: QdrantClient) -> None:
    ensure_collection(client, SPEC)
    before = client.get_collection(COLLECTION)

    result = ensure_collection(client, SPEC)

    assert not result.created_collection
    assert not result.recorded_embedding_spec
    assert result.created_indexes == ()
    assert client.get_collection(COLLECTION) == before


def test_spec_is_recorded_on_a_collection_without_it(
    client: QdrantClient,
) -> None:
    create_collection_by_hand(client, metadata={"owner": "trialmatch"})

    result = ensure_collection(client, SPEC)

    assert not result.created_collection
    assert result.recorded_embedding_spec
    assert metadata(client) == {
        "owner": "trialmatch",
        "embedding_spec": SPEC.model_dump(mode="json"),
    }


def test_each_spec_gets_its_own_collection(client: QdrantClient) -> None:
    ensure_collection(client, SPEC)

    result = ensure_collection(client, OTHER_SPEC)

    assert result.created_collection
    assert result.collection == collection_name(OTHER_SPEC) != COLLECTION
    assert client.collection_exists(COLLECTION)


def test_run_after_partial_setup_creates_only_the_missing_indexes(
    client: QdrantClient,
) -> None:
    create_collection_by_hand(client)
    client.create_payload_index(COLLECTION, "sex", qm.PayloadSchemaType.KEYWORD)
    client.create_payload_index(COLLECTION, "nct_id", qm.PayloadSchemaType.KEYWORD)

    result = ensure_collection(client, SPEC)

    assert not result.created_collection
    assert set(result.created_indexes) == {
        "min_age_years",
        "max_age_years",
        "last_seen_at",
    }
    assert index_types(client).keys() == PAYLOAD_INDEXES.keys()


@pytest.mark.parametrize(
    "overrides",
    [
        {
            "vectors_config": {
                "dense": qm.VectorParams(size=384, distance=qm.Distance.COSINE)
            }
        },
        {
            "vectors_config": {
                "dense": qm.VectorParams(size=768, distance=qm.Distance.DOT)
            }
        },
        {"vectors_config": qm.VectorParams(size=768, distance=qm.Distance.COSINE)},
        {"sparse_vectors_config": {}},
        {"sparse_vectors_config": {"bm25": qm.SparseVectorParams()}},
        {"metadata": {"embedding_spec": OTHER_SPEC.model_dump(mode="json")}},
    ],
    ids=[
        "dense-size",
        "dense-distance",
        "unnamed-dense",
        "no-sparse",
        "no-idf",
        "other-embedding-spec",
    ],
)
def test_incompatible_collection_raises_and_is_left_intact(
    client: QdrantClient, overrides: dict[str, Any]
) -> None:
    create_collection_by_hand(client, **overrides)
    before = client.get_collection(COLLECTION)

    with pytest.raises(IncompatibleCollectionError):
        ensure_collection(client, SPEC)

    assert client.get_collection(COLLECTION) == before


def test_index_with_the_wrong_type_raises(client: QdrantClient) -> None:
    create_collection_by_hand(client)
    client.create_payload_index(COLLECTION, "sex", qm.PayloadSchemaType.INTEGER)

    with pytest.raises(IncompatibleCollectionError):
        ensure_collection(client, SPEC)

    assert index_types(client) == {"sex": qm.PayloadSchemaType.INTEGER}


def test_alias_is_created_then_moved_and_old_collections_stay(
    client: QdrantClient,
) -> None:
    first = ensure_collection(client, SPEC).collection
    second = ensure_collection(client, OTHER_SPEC).collection
    assert alias_target(client) is None

    assert point_alias(client, first)
    assert alias_target(client) == first
    assert not point_alias(client, first)

    assert point_alias(client, second)
    assert alias_target(client) == second
    assert {c.name for c in client.get_collections().collections} == {first, second}


def test_a_real_collection_named_like_the_alias_blocks_it_and_is_kept(
    client: QdrantClient,
) -> None:
    check_alias_free(client)
    client.create_collection(ALIAS, vectors_config={})

    with pytest.raises(AliasBlockedError):
        check_alias_free(client)

    assert client.collection_exists(ALIAS)


def test_point_id_is_stable_and_differs_per_trial() -> None:
    assert point_id("NCT01234567") == point_id("NCT01234567")
    assert point_id("NCT01234567") != point_id("NCT07654321")


def test_payload_round_trips_through_qdrant(client: QdrantClient) -> None:
    ensure_collection(client, SPEC)
    trial = make_trial()
    payload = TrialPoint.from_trial(
        trial, RUN_STARTED.astimezone(datetime.timezone.max)
    ).model_dump(mode="json")
    client.upsert(
        COLLECTION,
        [qm.PointStruct(id=point_id(trial.nct_id), vector={}, payload=payload)],
    )

    [point] = client.retrieve(COLLECTION, [point_id(trial.nct_id)])
    assert point.payload is not None
    stored = TrialPoint.model_validate(point.payload)
    assert Trial.model_validate(point.payload) == trial
    assert stored.last_seen_at == RUN_STARTED
    assert stored.last_seen_at.utcoffset() == datetime.timedelta(0)
    assert point.payload["content_hash"] == trial.content_hash
    stale, _ = client.scroll(
        COLLECTION,
        qm.Filter(
            must=qm.FieldCondition(
                key="last_seen_at",
                range=qm.DatetimeRange(lt=RUN_STARTED + datetime.timedelta(days=1)),
            )
        ),
    )
    assert [p.id for p in stale] == [str(point_id(trial.nct_id))]


def test_trial_point_rejects_a_naive_last_seen_at() -> None:
    with pytest.raises(ValidationError):
        TrialPoint.from_trial(make_trial(), datetime.datetime(2026, 12, 4, 3, 0))
