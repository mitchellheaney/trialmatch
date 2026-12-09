from typing import Any

import pytest
from qdrant_client import QdrantClient
from qdrant_client import models as qm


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
def client() -> QdrantClient:
    return ServerLikeQdrant()
