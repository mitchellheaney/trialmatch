import datetime
from typing import Any

import pytest
from pydantic import ValidationError
from qdrant_client import QdrantClient
from qdrant_client import models as qm

from trialmatch_agent.encoders.pinned_models import (
    ARTICLE_ENCODER,
    BM25,
    QUERY_ENCODER,
)
from trialmatch_agent.models import Trial, TrialSex
from trialmatch_agent.qdrant.collection import (
    COLLECTION,
    PAYLOAD_INDEXES,
    IncompatibleCollectionError,
    ensure_collection,
)
from trialmatch_agent.qdrant.points import TrialPoint, point_id

RUN_STARTED = datetime.datetime(2026, 12, 4, 3, 0, tzinfo=datetime.UTC)
# The models whose vectors the collection holds; the cross-encoder is not one.
INDEX_REVISIONS = {
    "ncbi/MedCPT-Article-Encoder": ARTICLE_ENCODER.revision,
    "ncbi/MedCPT-Query-Encoder": QUERY_ENCODER.revision,
    "Qdrant/bm25": BM25.revision,
}


class ServerLikeQdrant(QdrantClient):
    """In-memory Qdrant that keeps payload indexes and on_disk_payload.

    Local mode ignores both, so on its own it cannot show that setup made them.
    """

    def __init__(self) -> None:
        super().__init__(":memory:")
        self.on_disk_payload: dict[str, bool | None] = {}
        self.indexes: dict[str, dict[str, qm.PayloadSchemaType]] = {}

    def create_collection(
        self, collection_name: str, *args: Any, **kwargs: Any
    ) -> bool:
        self.on_disk_payload[collection_name] = kwargs.get("on_disk_payload")
        self.indexes[collection_name] = {}
        return super().create_collection(collection_name, *args, **kwargs)

    def create_payload_index(
        self,
        collection_name: str,
        field_name: str,
        field_schema: Any = None,
        *args: Any,
        **kwargs: Any,
    ) -> qm.UpdateResult:
        assert isinstance(field_schema, qm.PayloadSchemaType)
        self.indexes[collection_name][field_name] = field_schema
        return qm.UpdateResult(operation_id=0, status=qm.UpdateStatus.COMPLETED)

    def get_collection(self, collection_name: str, **kwargs: Any) -> qm.CollectionInfo:
        info = super().get_collection(collection_name, **kwargs)
        params = info.config.params.model_copy(
            update={"on_disk_payload": self.on_disk_payload[collection_name]}
        )
        schema = {
            field: qm.PayloadIndexInfo(data_type=data_type, points=0)
            for field, data_type in self.indexes[collection_name].items()
        }
        config = info.config.model_copy(update={"params": params})
        return info.model_copy(update={"config": config, "payload_schema": schema})


@pytest.fixture
def client() -> ServerLikeQdrant:
    return ServerLikeQdrant()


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
    client: ServerLikeQdrant,
) -> None:
    result = ensure_collection(client)

    assert result.created_collection
    assert result.recorded_model_revisions
    assert set(result.created_indexes) == set(PAYLOAD_INDEXES)
    assert metadata(client) == {"model_revisions": INDEX_REVISIONS}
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


def test_second_run_is_a_no_op(client: ServerLikeQdrant) -> None:
    ensure_collection(client)
    before = client.get_collection(COLLECTION)

    result = ensure_collection(client)

    assert not result.created_collection
    assert not result.recorded_model_revisions
    assert result.created_indexes == ()
    assert client.get_collection(COLLECTION) == before


def test_revisions_are_recorded_on_a_collection_without_them(
    client: ServerLikeQdrant,
) -> None:
    create_collection_by_hand(client, metadata={"owner": "trialmatch"})

    result = ensure_collection(client)

    assert not result.created_collection
    assert result.recorded_model_revisions
    assert metadata(client) == {
        "owner": "trialmatch",
        "model_revisions": INDEX_REVISIONS,
    }


def test_run_after_partial_setup_creates_only_the_missing_indexes(
    client: ServerLikeQdrant,
) -> None:
    create_collection_by_hand(client)
    client.create_payload_index(COLLECTION, "sex", qm.PayloadSchemaType.KEYWORD)
    client.create_payload_index(COLLECTION, "nct_id", qm.PayloadSchemaType.KEYWORD)

    result = ensure_collection(client)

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
        {
            "metadata": {
                "model_revisions": INDEX_REVISIONS
                | {"ncbi/MedCPT-Article-Encoder": "0" * 40}
            }
        },
    ],
    ids=[
        "dense-size",
        "dense-distance",
        "unnamed-dense",
        "no-sparse",
        "no-idf",
        "other-model-revision",
    ],
)
def test_incompatible_collection_raises_and_is_left_intact(
    client: ServerLikeQdrant, overrides: dict[str, Any]
) -> None:
    create_collection_by_hand(client, **overrides)
    before = client.get_collection(COLLECTION)

    with pytest.raises(IncompatibleCollectionError):
        ensure_collection(client)

    assert client.get_collection(COLLECTION) == before


def test_index_with_the_wrong_type_raises(client: ServerLikeQdrant) -> None:
    create_collection_by_hand(client)
    client.create_payload_index(COLLECTION, "sex", qm.PayloadSchemaType.INTEGER)

    with pytest.raises(IncompatibleCollectionError):
        ensure_collection(client)

    assert index_types(client) == {"sex": qm.PayloadSchemaType.INTEGER}


def test_point_id_is_stable_and_differs_per_trial() -> None:
    assert point_id("NCT01234567") == point_id("NCT01234567")
    assert point_id("NCT01234567") != point_id("NCT07654321")


def test_payload_round_trips_through_qdrant(client: ServerLikeQdrant) -> None:
    ensure_collection(client)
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
