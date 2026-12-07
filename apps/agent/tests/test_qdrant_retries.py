import httpx
import pytest
from qdrant_client.common.client_exceptions import ResourceExhaustedResponse
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from trialmatch_agent.qdrant.client import qdrant_retrying


def http_error(status: int) -> UnexpectedResponse:
    return UnexpectedResponse(status, "", b"{}", httpx.Headers())


class Flaky:
    """Raises each given error once, in order, then returns "ok"."""

    def __init__(self, *errors: Exception) -> None:
        self.errors = list(errors)
        self.calls = 0

    def __call__(self) -> str:
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return "ok"


@pytest.mark.parametrize(
    "error",
    [
        http_error(503),
        http_error(500),
        http_error(429),
        ResponseHandlingException(httpx.ConnectError("refused")),
        ResponseHandlingException(httpx.ReadTimeout("slow")),
    ],
    ids=["503", "500", "429", "connect", "timeout"],
)
def test_transient_errors_are_retried(error: Exception) -> None:
    sleeps: list[float] = []
    flaky = Flaky(error, error)

    assert qdrant_retrying(sleeps.append)(flaky) == "ok"

    assert flaky.calls == 3
    assert len(sleeps) == 2


@pytest.mark.parametrize(
    "error",
    [
        http_error(400),
        http_error(404),
        ResponseHandlingException(ValueError("bad response body")),
    ],
    ids=["400", "404", "parse-error"],
)
def test_other_errors_are_raised_at_once(error: Exception) -> None:
    sleeps: list[float] = []
    flaky = Flaky(error)

    with pytest.raises(type(error)):
        qdrant_retrying(sleeps.append)(flaky)

    assert flaky.calls == 1
    assert sleeps == []


def test_retry_after_is_honoured_up_to_a_cap() -> None:
    sleeps: list[float] = []
    flaky = Flaky(
        ResourceExhaustedResponse("slow down", 7),
        ResourceExhaustedResponse("slow down", 3600),
    )

    assert qdrant_retrying(sleeps.append)(flaky) == "ok"

    assert sleeps == [7.0, 60.0]


def test_retries_stop_after_five_attempts() -> None:
    sleeps: list[float] = []
    flaky = Flaky(*[http_error(503) for _ in range(5)])

    with pytest.raises(UnexpectedResponse):
        qdrant_retrying(sleeps.append)(flaky)

    assert flaky.calls == 5
    assert len(sleeps) == 4
