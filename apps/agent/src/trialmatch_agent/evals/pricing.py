"""What Claude calls cost, from the per-model list prices.

Prices are USD per million tokens, from
https://platform.claude.com/docs/en/about-claude/pricing (checked
2026-12-23). Cache writes are priced at the 5-minute rate, the TTL the
checker's `ephemeral` cache_control uses.
"""

from typing import NamedTuple

from trialmatch_agent.models import Usage

# Haiku 5.5 prices a request whose prompt (input plus cache reads and writes)
# exceeds this at a higher tier, which PRICES does not hold.
_HAIKU_TIER_TOKENS = 100_000
_HAIKU = "claude-haiku-5-5"


class Price(NamedTuple):
    """One model's list prices in USD per million tokens."""

    input: float
    output: float
    cache_read: float
    cache_write: float


PRICES = {
    "claude-opus-5-5": Price(input=4.0, output=20.0, cache_read=0.20, cache_write=5.0),
    "claude-sonnet-5-5": Price(
        input=2.0, output=10.0, cache_read=0.10, cache_write=2.50
    ),
    _HAIKU: Price(input=0.10, output=0.50, cache_read=0.01, cache_write=0.125),
}


class UnpricedCallError(ValueError):
    """A call used a model, or a price tier, that PRICES does not hold."""


def cost_usd(model: str, usage: Usage) -> float:
    """What one call with usage on model costs at list price."""
    price = PRICES.get(model)
    if price is None:
        raise UnpricedCallError(f"no price for model {model!r}")
    prompt = (
        usage.input_tokens
        + usage.cache_read_input_tokens
        + usage.cache_creation_input_tokens
    )
    if model == _HAIKU and prompt > _HAIKU_TIER_TOKENS:
        raise UnpricedCallError(
            f"a {prompt}-token prompt is in Haiku's long-prompt tier"
        )
    return (
        usage.input_tokens * price.input
        + usage.output_tokens * price.output
        + usage.cache_read_input_tokens * price.cache_read
        + usage.cache_creation_input_tokens * price.cache_write
    ) / 1_000_000
