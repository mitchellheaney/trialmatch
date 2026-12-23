import pytest

from trialmatch_agent.evals.pricing import UnpricedCallError, cost_usd
from trialmatch_agent.models import Usage


def test_prices_each_kind_of_token_at_its_own_rate() -> None:
    usage = Usage(
        input_tokens=1_000,
        output_tokens=2_000,
        cache_read_input_tokens=10_000,
        cache_creation_input_tokens=4_000,
    )

    # Opus 5.5: $4 input, $20 output, $0.20 cache read, $5 cache write per MTok.
    assert cost_usd("claude-opus-5-5", usage) == pytest.approx(
        0.004 + 0.040 + 0.002 + 0.020
    )


def test_prices_a_short_haiku_prompt_at_haiku_rates() -> None:
    usage = Usage(input_tokens=50_000, output_tokens=1_000_000)

    assert cost_usd("claude-haiku-5-5", usage) == pytest.approx(0.005 + 0.50)


def test_an_unknown_model_raises_rather_than_costing_nothing() -> None:
    with pytest.raises(UnpricedCallError, match="claude-opus-9"):
        cost_usd("claude-opus-9", Usage(input_tokens=10))


def test_a_haiku_prompt_in_the_long_prompt_tier_raises() -> None:
    usage = Usage(input_tokens=60_000, cache_read_input_tokens=60_000)

    with pytest.raises(UnpricedCallError, match="long-prompt tier"):
        cost_usd("claude-haiku-5-5", usage)
