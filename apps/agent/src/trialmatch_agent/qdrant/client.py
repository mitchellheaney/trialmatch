"""Connect to the configured Qdrant."""

from qdrant_client import QdrantClient

from trialmatch_agent.config import Settings


def make_qdrant_client(settings: Settings) -> QdrantClient:
    """A Qdrant client for the configured URL, with a request timeout."""
    api_key = settings.qdrant_api_key
    return QdrantClient(
        url=str(settings.qdrant_url),
        api_key=api_key.get_secret_value() if api_key else None,
        timeout=30,
    )
