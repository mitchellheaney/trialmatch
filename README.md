# TrialMatch

Match a patient note to clinical trials the patient may qualify for, with a
criterion-by-criterion explanation for each match. Every AI stage is scored
against NIST's graded TREC Clinical Trials labels.

> Portfolio demo, not medical advice. Uses only synthetic (Synthea) and TREC
> benchmark patients.

## Status

Phase 0: skeleton. The web app (`apps/web`, T3-style: Next.js, tRPC, Kysely,
Tailwind) has sign-up and log-in (Google or email and password, through
Supabase Auth) and an account page. The
agent service (`apps/agent`) has a `/health` route. The pipeline and evals are
still to come.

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
cp apps/web/.env.example apps/web/.env.local   # fill in from `supabase status`
pnpm dev                # http://localhost:3000
```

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

Database migrations go to the hosted Supabase project with
`supabase link --project-ref <ref>` (once) and `supabase db push --remote`, run before
deploying code that needs the new schema. Hosted auth
settings (providers, redirect URLs, email templates, SMTP) live in the Supabase
dashboard; `supabase/config.jsonc` only configures the local stack.

The agent service deploys to Modal: `cd apps/agent && uv run modal deploy
modal_app.py` (run `uv run modal setup` once to log in). Set the deployed URL as
`AGENT_URL` in Vercel.
