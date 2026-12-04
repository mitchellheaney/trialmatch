"""Page through CT.gov's recruiting studies, one request at a time, with retries."""

import logging
import time
from collections.abc import Callable, Iterator, Mapping

import httpx
from tenacity import (
    RetryCallState,
    Retrying,
    before_sleep_log,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from trialmatch_agent import __version__
from trialmatch_agent.ctgov.api_schema import FIELDS, StudiesResponse
from trialmatch_agent.ctgov.convert import TrialPage, studies_to_trials

logger = logging.getLogger(__name__)

BASE_URL = "https://clinicaltrials.gov/api/v2"
MAX_PAGE_SIZE = 1000
_MAX_ATTEMPTS = 5
_MAX_WAIT_SECONDS = 60.0


def make_ctgov_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    """An httpx client for the CT.gov API with a timeout and a generic User-Agent."""
    return httpx.Client(
        base_url=BASE_URL,
        timeout=30.0,
        headers={"User-Agent": f"trialmatch-agent/{__version__}"},
        transport=transport,
    )


def fetch_recruiting_trials(
    client: httpx.Client,
    *,
    page_size: int = MAX_PAGE_SIZE,
    sleep: Callable[[float], None] = time.sleep,
) -> tuple[int, Iterator[TrialPage]]:
    """Fetch page one now and return CT.gov's totalCount with every page lazily."""
    params: dict[str, str | int] = {
        "filter.overallStatus": "RECRUITING",
        "pageSize": page_size,
        "countTotal": "true",
        "fields": FIELDS,
    }
    first = _fetch_page_with_retries(client, params, sleep)
    # CT.gov only reports totalCount on the first page.
    if first.total_count is None:
        raise ValueError("CT.gov omitted totalCount despite countTotal=true")

    def all_pages() -> Iterator[TrialPage]:
        page = first
        while True:
            yield studies_to_trials(page.studies)
            if page.next_page_token is None:
                return
            page = _fetch_page_with_retries(
                client, params | {"pageToken": page.next_page_token}, sleep
            )

    return first.total_count, all_pages()


def _fetch_page_with_retries(
    client: httpx.Client,
    params: Mapping[str, str | int],
    sleep: Callable[[float], None],
) -> StudiesResponse:
    retrying = Retrying(
        retry=retry_if_exception(_is_retryable_error),
        wait=_retry_delay_seconds,
        stop=stop_after_attempt(_MAX_ATTEMPTS),
        sleep=sleep,
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    return retrying(_fetch_page_once, client, params)


def _fetch_page_once(
    client: httpx.Client, params: Mapping[str, str | int]
) -> StudiesResponse:
    response = client.get("/studies", params=params)
    response.raise_for_status()
    return StudiesResponse.model_validate_json(response.content)


def _is_retryable_error(error: BaseException) -> bool:
    if isinstance(error, httpx.HTTPStatusError):
        code = error.response.status_code
        return code == 429 or code >= 500
    return isinstance(error, httpx.TransportError)


_exponential_backoff = wait_exponential_jitter(initial=1, max=30)


def _retry_delay_seconds(state: RetryCallState) -> float:
    error = state.outcome.exception() if state.outcome else None
    if isinstance(error, httpx.HTTPStatusError):
        retry_after = error.response.headers.get("Retry-After", "")
        if retry_after.isdigit():
            return min(float(retry_after), _MAX_WAIT_SECONDS)
    return _exponential_backoff(state)
