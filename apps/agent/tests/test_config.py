import pytest
from pydantic import ValidationError

from trialmatch_agent.config import ScoreWeights, Settings

ENV = {
    "ANTHROPIC_API_KEY": "sk-ant-test-secret",
    "QDRANT_URL": "http://localhost:6333",
    "QDRANT_API_KEY": "qdrant-test-secret",
    "AGENT_TOKEN": "agent-test-secret",
}


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    return monkeypatch


def load() -> Settings:
    return Settings(_env_file=None)


def unset_or_set(env: pytest.MonkeyPatch, name: str, value: str | None) -> None:
    if value is None:
        env.delenv(name)
    else:
        env.setenv(name, value)


def test_reads_settings_from_env(env: pytest.MonkeyPatch) -> None:
    settings = load()

    assert settings.anthropic_api_key.get_secret_value() == "sk-ant-test-secret"
    assert str(settings.qdrant_url) == "http://localhost:6333/"
    assert settings.agent_token.get_secret_value() == "agent-test-secret"


def test_secrets_are_hidden_from_repr(env: pytest.MonkeyPatch) -> None:
    shown = repr(load())

    for name in ("ANTHROPIC_API_KEY", "QDRANT_API_KEY", "AGENT_TOKEN"):
        assert ENV[name] not in shown


@pytest.mark.parametrize("value", [None, ""], ids=["unset", "empty"])
def test_missing_agent_token_is_rejected(
    env: pytest.MonkeyPatch, value: str | None
) -> None:
    unset_or_set(env, "AGENT_TOKEN", value)

    with pytest.raises(ValidationError):
        load()


@pytest.mark.parametrize("value", [None, ""], ids=["unset", "empty"])
def test_qdrant_api_key_is_optional(env: pytest.MonkeyPatch, value: str | None) -> None:
    unset_or_set(env, "QDRANT_API_KEY", value)

    assert load().qdrant_api_key is None


def test_score_weights_default_and_can_be_overridden_as_json(
    env: pytest.MonkeyPatch,
) -> None:
    assert load().score_weights == ScoreWeights()

    env.setenv("SCORE_WEIGHTS", '{"unknown_penalty": 0.02}')

    assert load().score_weights == ScoreWeights(
        disqualified_penalty=10.0, unknown_penalty=0.02
    )
