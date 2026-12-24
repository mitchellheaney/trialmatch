"""HTTP API that the web app's route handlers call.

The same FastAPI app runs locally under uvicorn and on Modal via
``modal_app.py``, so there is a single definition of the routes.
"""

import asyncio
import datetime
import hmac
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import cache
from typing import Annotated

from anthropic import AsyncAnthropic
from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from trialmatch_agent import __version__
from trialmatch_agent.config import Settings, get_settings
from trialmatch_agent.eligibility_criteria import TrialCheckError
from trialmatch_agent.encoders.bm25 import pinned_bm25
from trialmatch_agent.encoders.remote import RemoteEncoders
from trialmatch_agent.match import Pipeline, match
from trialmatch_agent.models import MatchResponse
from trialmatch_agent.note import InvalidNoteError, NoteParseError
from trialmatch_agent.qdrant.client import make_qdrant_client
from trialmatch_agent.qdrant.collection import last_refreshed


@asynccontextmanager
async def _lifespan(_: FastAPI) -> AsyncIterator[None]:
    # httpx logs every request URL at INFO, which would print the Qdrant URL,
    # so only this package's own JSON lines are let through at INFO.
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logging.getLogger("trialmatch_agent").setLevel(logging.INFO)
    yield


app = FastAPI(title="TrialMatch agent", version=__version__, lifespan=_lifespan)

_bearer = HTTPBearer(auto_error=False)


class MatchRequest(BaseModel):
    """The body of POST /match."""

    note: str


class IndexStatus(BaseModel):
    """The body GET /index-status returns."""

    refreshed_at: datetime.datetime | None


def require_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    """Reject a request whose bearer token is not the shared AGENT_TOKEN."""
    expected = settings.agent_token.get_secret_value().encode()
    if credentials is None or not hmac.compare_digest(
        credentials.credentials.encode(), expected
    ):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "missing or invalid bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )


@cache
def get_encoders() -> RemoteEncoders:
    """The handle to Modal's GPU Encoders class, shared by every request."""
    return RemoteEncoders()


@cache
def get_pipeline() -> Pipeline:
    """The pipeline's clients, built on first use and shared by every request."""
    settings = get_settings()
    encoders = get_encoders()
    return Pipeline(
        claude=AsyncAnthropic(api_key=settings.anthropic_api_key.get_secret_value()),
        qdrant=make_qdrant_client(settings),
        dense=encoders,
        sparse=pinned_bm25(),
        reranker=encoders,
        weights=settings.score_weights,
    )


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check used by the web app, local dev and deploy smoke tests."""
    return {"status": "ok", "version": __version__}


@app.get("/index-status", dependencies=[Depends(require_token)])
def index_status(
    pipeline: Annotated[Pipeline, Depends(get_pipeline)],
) -> IndexStatus:
    """When the daily sync last refreshed the trial index, for the landing page."""
    return IndexStatus(refreshed_at=last_refreshed(pipeline.qdrant))


@app.post(
    "/warm",
    dependencies=[Depends(require_token)],
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
)
async def post_warm(
    encoders: Annotated[RemoteEncoders, Depends(get_encoders)],
) -> None:
    """Start the GPU before the user's match, so the match skips the cold start."""
    await encoders.warm()


@app.post("/match", dependencies=[Depends(require_token)])
async def post_match(
    request: MatchRequest,
    pipeline: Annotated[Pipeline, Depends(get_pipeline)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> MatchResponse:
    """Rank the trials the patient in the note may qualify for."""
    # Error details are fixed or built from our own messages, never from the
    # note, so a failed request cannot echo patient text back or into logs.
    try:
        async with asyncio.timeout(settings.match_timeout_seconds):
            return await match(request.note, pipeline)
    except TimeoutError:
        raise HTTPException(
            status.HTTP_504_GATEWAY_TIMEOUT, "matching took too long"
        ) from None
    except InvalidNoteError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from None
    except (NoteParseError, TrialCheckError):
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Claude returned no usable result"
        ) from None
