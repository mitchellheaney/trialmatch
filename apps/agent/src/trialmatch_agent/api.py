"""HTTP API that the web app's route handlers call.

The same FastAPI app runs locally under uvicorn and on Modal via
``modal_app.py``, so there is a single definition of the routes.
"""

from fastapi import FastAPI

from trialmatch_agent import __version__

app = FastAPI(title="TrialMatch agent", version=__version__)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check used by the web app, local dev and deploy smoke tests."""
    return {"status": "ok", "version": __version__}
