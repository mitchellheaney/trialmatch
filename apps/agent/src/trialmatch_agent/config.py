"""Typed settings for the agent, read from the environment or a local .env."""

from functools import cache

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class ScoreWeights(BaseModel):
    """How much a disqualifying verdict and each unknown verdict cost a trial."""

    model_config = ConfigDict(frozen=True)

    # Larger than any inclusion share (at most 1) minus any plausible unknown
    # penalty, so a disqualified trial always ranks below a qualified one.
    disqualified_penalty: float = Field(default=10.0, ge=0)
    unknown_penalty: float = Field(default=0.01, ge=0)


class Settings(BaseSettings):
    """Secrets and endpoints the agent needs; see .env.example."""

    # Empty values count as unset, so a blank line copied from .env.example
    # leaves an optional key None and fails a required one.
    model_config = SettingsConfigDict(
        env_file=".env", env_ignore_empty=True, extra="ignore"
    )

    anthropic_api_key: SecretStr
    qdrant_url: HttpUrl
    qdrant_api_key: SecretStr | None = None
    agent_token: SecretStr
    # Set as JSON, for example SCORE_WEIGHTS='{"unknown_penalty": 0.02}'.
    score_weights: ScoreWeights = ScoreWeights()
    match_timeout_seconds: float = Field(default=90.0, gt=0)


@cache
def get_settings() -> Settings:
    """Load settings once, on first call rather than at import."""
    return Settings()
