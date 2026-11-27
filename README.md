# TrialMatch

Match a patient note to clinical trials the patient may qualify for, with a
criterion-by-criterion explanation for each match. Every AI stage is scored
against NIST's graded TREC Clinical Trials labels.

> Portfolio demo, not medical advice. Uses only synthetic (Synthea) and TREC
> benchmark patients.

## Status

Phase 0: skeleton. The Next.js web app (`apps/web`) and the agent service
(`apps/agent`, with a `/health` route) are set up; the pipeline, evals and
database are still to come.

## Run locally

Requires Node.js 22+, [pnpm](https://pnpm.io) (`corepack enable` picks up
the pinned version from `package.json`) and [uv](https://docs.astral.sh/uv/)
for the Python agent.

Web app:

```bash
pnpm install
pnpm dev                # http://localhost:3000
```

Agent service, in a second terminal:

```bash
cd apps/agent
uv sync
uv run uvicorn trialmatch_agent.api:app --reload --port 8000
curl http://localhost:8000/health
```

## Deploying

The web app deploys to Vercel. In the Vercel project settings, set the
**Root Directory** to `apps/web`. Vercel detects pnpm from the root
`pnpm-lock.yaml` and installs the workspace automatically.

The agent service deploys to Modal: `cd apps/agent && uv run modal deploy
modal_app.py` (run `uv run modal setup` once to log in). Set the deployed URL as
`AGENT_URL` in Vercel.
