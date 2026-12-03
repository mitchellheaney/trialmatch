"""Typed settings for the agent, read from the environment or a local .env."""

from functools import cache

from pydantic import HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Secrets and endpoints the agent needs; see .env.example."""

    # Empty values count as unset, so a blank line copied from .env.example
    # leaves an optional key None and fails a required one.
    model_config = SettingsConfigDict(
        env_file=".env", env_ignore_empty=True, extra="ignore"
    )

    anthropic_api_key: SecretStr
    qdrant_url: HttpUrl
    # Local Docker Qdrant runs without a key; Qdrant Cloud needs one.
    qdrant_api_key: SecretStr | None = None
    agent_token: SecretStr


@cache
def get_settings() -> Settings:
    """Load settings once, on first call rather than at import."""
    return Settings()
