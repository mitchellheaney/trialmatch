# TrialMatch

Match a patient note to clinical trials the patient may qualify for, with a
criterion-by-criterion explanation for each match. Every AI stage is scored
against NIST's graded TREC Clinical Trials labels.

> Portfolio demo, not medical advice. Uses only synthetic (Synthea) and TREC
> benchmark patients.

## Status

The first version works from note to ranked trials. A signed-in user pastes a
note at `/match` and gets about 10 recruiting trials, best fit first. Each
criterion is marked met, not met or unknown, with the quoted evidence.

- `apps/web` (T3-style: Next.js, tRPC, Kysely, Tailwind) has the landing page,
  sign-up and log-in (Google or email and password, through Supabase Auth), an
  account page and the matcher.
- `apps/agent` (FastAPI on Modal) runs the matching pipeline behind
  `POST /match`.

The evals are still to come.

## Run locally

Requires Node.js 22+, [pnpm](https://pnpm.io) (`corepack enable` picks up
the pinned version from `package.json`) and [uv](https://docs.astral.sh/uv/)
for the Python agent, plus Docker and the
[Supabase CLI](https://supabase.com/docs/guides/local-development)
(`brew install supabase/tap/supabase`) for the local database.

Database and auth (local Supabase stack in Docker):

```bash
pnpm db:start           # prints the API URL and publishable key
pnpm db:test            # pgTAP tests for RLS and rate limiting
pnpm db:types           # regenerate Kysely types after a migration
```

Emails sent by local Auth (sign-up confirmations) show up in Mailpit at
http://127.0.0.1:54324. For Google sign-in locally, copy
`supabase/.env.example` to `supabase/.env`, fill in the OAuth client, and
restart the stack.

Web app:

```bash
pnpm install
cp apps/web/.env.example apps/web/.env.local   # then fill it in
pnpm dev                # http://localhost:3000
```

The Supabase values come from `supabase status`. `AGENT_URL` and `AGENT_TOKEN`
point at the agent: use `http://localhost:8000` with the service below running,
or the deployed Modal URL. The token must equal the agent's own `AGENT_TOKEN`.

The landing page is at `/` and the matcher at `/match`.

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
`pnpm-lock.yaml` and installs the workspace automatically. Set these for
Production and Preview (the build fails if any is missing, see
`apps/web/src/env.ts`):

- `DATABASE_URL`: Supabase dashboard → Connect → Transaction pooler (port 6543)
- `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`
- `AGENT_URL`: the URL of the deployed agent service
- `AGENT_TOKEN`: the `AGENT_TOKEN` value in the `trialmatch-agent` Modal Secret

Database migrations go to the hosted Supabase project automatically: on every
push to `main` that changes `supabase/migrations`,
`.github/workflows/deploy-db.yml` runs `supabase db push`. It needs three
GitHub Actions secrets: `SUPABASE_ACCESS_TOKEN` (a personal access token),
`SUPABASE_DB_PASSWORD` (the database password) and `SUPABASE_PROJECT_ID` (the
project ref). To push by hand, run `supabase db push --remote`. Hosted auth
settings (providers, redirect URLs, email templates, SMTP) live in the Supabase
dashboard; `supabase/config.jsonc` only configures the local stack.

The agent service deploys to Modal: `cd apps/agent && uv run modal deploy
modal_app.py` (run `uv run modal setup` once to log in). It prints the URL to use
as `AGENT_URL` in Vercel.
