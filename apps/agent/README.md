# TrialMatch agent

Python service that runs the matching pipeline (LangGraph) behind a FastAPI
app. It deploys to Modal; the Next.js route handlers in `apps/web` call it
over HTTP using `AGENT_URL`.

## Configuration

Settings come from the environment or a `.env` file in this directory. Copy
`.env.example` to `.env` and fill it in; deployed values live in Modal Secrets.

## Run locally

Requires [uv](https://docs.astral.sh/uv/). From this directory:

```bash
uv sync                                                    # install deps
uv run uvicorn trialmatch_agent.api:app --reload --port 8000
curl http://localhost:8000/health                          # {"status":"ok",...}
```

Or run it on Modal with a hot-reloading dev URL (needs `uv run modal setup` once):

```bash
uv run modal serve modal_app.py
```

## Checks

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## Deploy

```bash
uv run modal deploy modal_app.py
```
