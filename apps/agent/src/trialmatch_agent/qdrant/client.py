"""Connect to the configured Qdrant, and retry its transient errors."""

import logging
import time
from collections.abc import Callable

import httpx
from qdrant_client import QdrantClient
from qdrant_client.common.client_exceptions import ResourceExhaustedResponse
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse
from tenacity import (
    RetryCallState,
    Retrying,
    before_sleep_log,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from trialmatch_agent.config import Settings

logger = logging.getLogger(__name__)

_MAX_ATTEMPTS = 5
_MAX_WAIT_SECONDS = 60.0


def make_qdrant_client(settings: Settings) -> QdrantClient:
    """A Qdrant client for the configured URL, with a request timeout."""
    api_key = settings.qdrant_api_key
    return QdrantClient(
        url=str(settings.qdrant_url),
        api_key=api_key.get_secret_value() if api_key else None,
        timeout=30,
    )


def qdrant_retrying(sleep: Callable[[float], None] = time.sleep) -> Retrying:
    """Bounded, jittered retries of Qdrant calls on transport errors, 429 and 5xx.

    Call it as retrying(client.method, *args); only wrap idempotent calls.
    """
    return Retrying(
        retry=retry_if_exception(_is_retryable_error),
        wait=_retry_delay_seconds,
        stop=stop_after_attempt(_MAX_ATTEMPTS),
        sleep=sleep,
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )


def _is_retryable_error(error: BaseException) -> bool:
    # qdrant_client raises ResourceExhaustedResponse for a 429 with Retry-After,
    # UnexpectedResponse for any other non-2xx, and wraps transport failures
    # (and response parse errors) in ResponseHandlingException.
    if isinstance(error, ResourceExhaustedResponse):
        return True
    if isinstance(error, UnexpectedResponse):
        code = error.status_code
        return code is not None and (code == 429 or code >= 500)
    if isinstance(error, ResponseHandlingException):
        return isinstance(error.source, httpx.TransportError)
    return False


_exponential_backoff = wait_exponential_jitter(initial=1, max=30)


def _retry_delay_seconds(state: RetryCallState) -> float:
    error = state.outcome.exception() if state.outcome else None
    if isinstance(error, ResourceExhaustedResponse):
        return min(float(error.retry_after_s), _MAX_WAIT_SECONDS)
    return _exponential_backoff(state)
