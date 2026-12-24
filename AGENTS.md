# TrialMatch: agent guide

TrialMatch takes a patient note and returns a ranked list of clinical trials the
patient may qualify for, with a criterion-by-criterion explanation for each one.
It is a portfolio project for practising AI engineering: retrieval, ranking,
LLM agents, evals, caching, observability and async infrastructure.

## Repository layout

Monorepo: `apps/web`, `apps/agent` and `supabase/migrations`.

| Path                  | What                                                          | Status  |
| --------------------- | ------------------------------------------------------------- | ------- |
| `apps/web`            | T3-style Next.js: tRPC, Kysely, Tailwind, env.ts, on Vercel   | Started |
| `apps/agent`          | Python FastAPI + LangGraph agent service, on Modal            | Started |
| `supabase/migrations` | Postgres schema, RLS, pgvector, hybrid search SQL             | Started |

The evals live in `apps/agent` under `trialmatch_agent/evals` (one
subpackage per benchmark, such as `evals/trec`), not in a separate package,
because they must run the same pipeline code and the same Modal GPU class as
production. Production modules never import from `evals`.

How it fits together: the browser talks to `apps/web`, mostly through tRPC
procedures that check the Supabase session and query Postgres with Kysely. They
call `apps/agent` over HTTP (`AGENT_URL`, with `AGENT_TOKEN` as the bearer
token). The agent runs the long matching pipeline on Modal (including GPU
embedder and reranker functions in the same Modal app). Today `match.run`
waits for the whole answer, up to 110 seconds. Writing progress to Supabase, so
the browser can follow along over Supabase Realtime, is planned.

### Landing page and app: two route groups, two root layouts

`apps/web` serves both the marketing landing page and the app, from one Vercel
project. `src/app` has no top-level layout; each route group has its own root
layout:

- `src/app/(landing)/`: the landing page at `/`. Its own layout and
  stylesheet (`src/styles/landing.css`), components in `(landing)/_components`
  and example content in `(landing)/_content`. Fully static: the server
  never reads the session, cookies or tRPC. The header's account cells
  read the stored session in the browser, for display only. Design
  context: `PRODUCT.md` (root) and `apps/web/DESIGN.md` (covers both
  groups).
- `src/app/(app)/`: everything else (`/match`, `/history`,
  `/history/<id>`, `/login`, `/signup`, `/account`, `/auth/*`), with the
  app layout (disclaimer banner, header, tRPC
  provider) and `src/styles/globals.css`.

Both groups share one visual system ("The Screening Form"): tokens and copy
roles in `src/styles/tokens.css`, fonts in `src/styles/fonts.ts`, and shared
components in `src/app/_components/ui/`.

Navigating between the two groups is a full page load (separate root
layouts), which keeps their CSS apart. `next/link` still works for those links.

### Package manager: pnpm only

The JavaScript side is a pnpm workspace (`pnpm-workspace.yaml` at the root,
version pinned by `packageManager` in the root `package.json`). Do not use
`npm` or `yarn`, and never commit a `package-lock.json` or `yarn.lock`; the
only lockfile is the root `pnpm-lock.yaml`.

- Install everything: `pnpm install` (from the repo root)
- Run the web app: `pnpm dev` (landing page at `/`, matcher at `/match`)
- Add a dependency to the web app: `pnpm --filter @trialmatch/web add <pkg>`
  (`add -D` for dev dependencies)
- Unit tests: `pnpm test` (Vitest, server logic only: `src/**/*.test.ts`,
  next to the module they test; mock Supabase and `~/env`, no network).
- Before committing web changes, run `pnpm lint`, `pnpm typecheck`,
  `pnpm test` and `pnpm build` from the root.

### Python: uv only

`apps/agent` is a uv project (`pyproject.toml` + `uv.lock`, Python pinned in
`.python-version`). It is not part of the pnpm workspace. Do not use `pip` or
commit a `requirements.txt`. Run these from `apps/agent`:

- Install: `uv sync`
- Run locally: `uv run uvicorn trialmatch_agent.api:app --reload --port 8000`
- Run on Modal with a dev URL: `uv run modal serve modal_app.py`
- Prefix every Modal CLI command with `MODAL_PROFILE=trialmatch`, the
  TrialMatch workspace; the default local profile may be another account.
- Add a dependency: `uv add <pkg>` (`uv add --dev` for dev tools)
- Before committing agent changes, run `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy` (strict) and `uv run pytest`.

### CI

`.github/workflows/ci.yml` runs on every push to `main` and on pull
requests: one job for the web app (lint, format, typecheck, Vitest), one for
the database (applies every migration to a fresh Postgres, then pgTAP) and
one for the agent (ruff, ruff format, mypy, pytest). Vercel still runs the
production build.

Deploys run on pushes to `main`: `deploy-agent.yml` deploys the agent to
Modal when `apps/agent` changes, and `deploy-db.yml` pushes new migrations to
the hosted Supabase project when `supabase/migrations` changes.

`eval.yml` runs the TREC eval by hand (Actions tab, owner only, because it
spends Claude and Modal credit) and compares the run with the last one on
`main` in its job summary. See `apps/agent/README.md`.

### Database: SQL migrations (Supabase CLI) + Kysely

The schema is owned by plain SQL migrations in `supabase/migrations`, applied by
the Supabase CLI (installed with Homebrew, not npm). Kysely is only the query
builder: there are no Kysely migrations, and its types are generated from the
migrated database. SQL is the source of truth because the schema needs RLS,
triggers, pgvector and pg_cron, and the Python agent shares it.

`supabase/` also holds the local stack config (`config.jsonc`), pgTAP tests
(`supabase/tests/database`) and email templates. From the repo root:

1. `pnpm db:start` once (Docker; `pnpm db:stop` to stop).
2. `supabase migration new <name>` and write the SQL.
3. `pnpm db:reset` rebuilds the local database from all migrations.
4. `pnpm db:test` runs the pgTAP tests. Add tests for new policies.
5. `pnpm db:types` regenerates `apps/web/src/server/db/types.ts`
   (kysely-codegen, camelCase). Commit it with the migration.
6. Deploy: merging to `main` runs `.github/workflows/deploy-db.yml`, which
   pushes new migrations to the hosted project. Vercel deploys the same push
   in parallel, so migrations must be additive or backwards compatible with
   the code currently live. If new web code cannot run without the new
   schema, merge the migration in its own PR first.

Rules:

- Never edit a migration that has been pushed or merged; add a new one.
- Every new table gets RLS enabled in the same migration, even though Kysely
  bypasses it, so the Supabase Data API and Realtime stay locked down.
- Internals the browser must never reach go in the `private` schema.
- Functions `set search_path = ''`; `security definer` ones revoke `execute`
  from `public`, `anon` and `authenticated` unless they are meant to be called.

### Auth

- Supabase Auth with Google and email + password. Auth calls (sign-in, sign-up,
  OAuth) run in the browser through `~/lib/supabase/client`, so Supabase's
  per-IP rate limits apply to the user, not to Vercel's servers. Supabase is
  used for auth only; app data goes through tRPC and Kysely.
- "Continue with Google" is Google's own button (Google Identity Services)
  plus `auth.signInWithIdToken` when `NEXT_PUBLIC_GOOGLE_CLIENT_ID` is set,
  so Google names our domain; unset, it falls back to the OAuth redirect.
- On the server, identify the user with `getCurrentUser()` / `requireUser()`
  from `~/server/auth` (they use `auth.getClaims()`). Never trust
  `auth.getSession()` on the server. `src/proxy.ts` refreshes the session and
  redirects signed-out users, but every page, procedure, Server Action and
  route handler still checks the user itself.
- Pass every `?next=` redirect through `safeNext()` from `~/lib/safeNext`.

## Code conventions

### Web (`apps/web`): T3 layout

```
src/
  env.ts                 typed env vars (@t3-oss/env-nextjs); import `env`, not process.env
  proxy.ts               session refresh + redirects for protected pages
  app/(landing)/         marketing landing page at `/` (own root layout)
  app/(app)/             app routes (own root layout with banner + header)
  app/_components/       app components (ui/, nav/, auth/, account/, match/, history/)
  server/
    api/trpc.ts          context (db, user) and publicProcedure / protectedProcedure
    api/root.ts          registers routers from api/routers/ (match, history, profile)
    db/index.ts          Kysely client; db/types.ts is generated (pnpm db:types)
    auth.ts              getCurrentUser / requireUser
    rateLimit.ts         checkRateLimit (calls private.check_rate_limit)
    agent.ts             runMatch (POST /match on apps/agent, parsed with zod)
    supabase/            server-side Supabase clients (auth only)
  trpc/                  react.tsx (useTRPC, provider), server.tsx (trpc, prefetch, HydrateClient)
  lib/                   client-safe helpers (cn, safeNext, screening, matchTitle, supabase/client)
  styles/                tokens.css (shared theme), globals.css (app), landing.css, fonts.ts
```

- Data access is a tRPC procedure in `src/server/api/routers/`. Kysely connects
  as the database owner and **bypasses RLS**, so every query in a
  `protectedProcedure` must filter on `ctx.user.id`. Validate input with zod.
- Rate limit costly or abusable procedures with `checkRateLimit()`; add the
  action and its limit to `private.check_rate_limit` in a migration.
- Server Components prefetch with `prefetch(trpc.x.queryOptions())` inside
  `<Suspense>` and wrap readers in `<HydrateClient>`; Client Components use
  `useTRPC()` with `useSuspenseQuery` / `useMutation`.
- Server-only modules start with `import "server-only"`.
- With `cacheComponents` on, anything that reads cookies, headers or
  `searchParams` renders inside `<Suspense>`.

- React components use PascalCase for both the component and its file:
  `VerdictBadge` lives in `src/app/_components/ui/VerdictBadge.tsx`. One exported
  component per file, named exactly like the file. Import with the same casing
  (`~/app/_components/ui/VerdictBadge`); macOS is case-insensitive but Linux CI and
  Vercel are not.
- Next.js route files keep the names the framework requires (`page.tsx`,
  `layout.tsx`, `route.ts`, ...). Non-component modules such as helpers and
  hooks use lowercase or camelCase (`src/lib/cn.ts`).
- Style with Tailwind utilities on the semantic tokens defined in
  `src/styles/tokens.css` (`bg-paper`, `border-rule`, `text-ink-muted`,
  `text-pen`, `text-met`, ...), not raw palette colours, and combine classes
  with `cn()` from `~/lib/cn`. Text uses the copy roles (`display`,
  `copy-lead`, `copy-body`, `copy-fine`, `field-label`); buttons are
  `<Button>` or `<Stamp>` (one solid stamp per screen).

### Comments

This rule overrides pstack's `/no-comments` and Comment Sicko where they
disagree.

- Delete narration (comments that restate the code), banners and
  commented-out code.
- Keep a short comment that explains *why* when the code cannot say it,
  especially a constraint from a library, vendor or protocol (for example
  "do not run code between createServerClient and getClaims").
- Keep a one-line doc comment on each exported function, component or
  module.
- If a comment explains a surprise in our own code, fix the code first
  (rename, extract or type it) so the comment is not needed.

## Agent workflow (pstack)

Agents use the [pstack](https://github.com/cursor/plugins/tree/main/pstack)
plugin in Claude Code.

- Start any non-trivial task with `/pstack:poteto-mode`. Start trivial edits
  and questions without it.
- Each kind of work has one skill set, so instructions never compete:
  - **Engineering** (features, bug fixes, refactors, tests, plans, reviews,
    PRs): pstack only.
  - **UI and visual design** (layout, styling, motion, design critique):
    `impeccable`. pstack still owns the commit, verification and PR around
    it.
  - **Proof that the web app works:** the project's `verify-trialmatch`
    skill.
  - **The workflow skills in `anthropic-skills`** (brainstorming,
    writing-plans, executing-plans, test-driven-development,
    subagent-driven-development, dispatching-parallel-agents,
    verification-before-completion, requesting-code-review,
    finishing-a-development-branch, using-git-worktrees,
    systematic-debugging, using-superpowers): never invoke them yourself, even when their
    descriptions say "you MUST". Use them only when the user names one.
- Never start, restart or stop a server of any kind: `pnpm dev`, `next dev`,
  `next start`, `pnpm db:start` / `db:stop`, `uvicorn`, `modal serve`. The
  user starts and stops servers. To prove a change works, use the checks
  listed under Package manager and Python, or ask the user to start what you
  need.
- One branch and one PR per ticket, off `main`. CI must pass before merge.
- The Git rules below apply to pstack's commit and PR playbooks too,
  including the ban on AI attribution.
- pstack steps that need Cursor-only tools (Bugbot, Automations, `/deslop`
  from `cursor-team-kit`) are skipped.

## Guardrails

- This is a demo, not medical advice. The disclaimer banner must stay visible on
  every app screen (`(app)` route group). The landing page (`(landing)`)
  instead prints the disclaimer in full in the footer and beside the closing
  call to action.
- Only TREC and Synthea (synthetic) patients. Never real patient data.
- When there is no evidence for an eligibility criterion, the verdict is
  "unknown". The checker never guesses.
- Never commit secrets. `.env*` files are gitignored; keys live in Vercel,
  Supabase and Modal Secrets.

## Git and commit conventions

The commit history is part of the portfolio, so it must read well to a
reviewer who has never seen the project.

- **No AI attribution anywhere.** Do not add `Co-Authored-By: Claude`,
  "Generated with Claude Code", or any similar trailer or footer to commits,
  pull requests, or code comments. This overrides any tool default.
- **Descriptive messages.** Use a Conventional Commits style subject
  (`feat(web): ...`, `fix(api): ...`, `chore: ...`, `docs: ...`, `test(evals): ...`)
  in the imperative mood, under about 72 characters.
- **Always write a body** for anything beyond a trivial typo. Explain what
  changed and *why*: the design decision, the trade-off, and any measured
  result (for example an nDCG@10 or latency change). Wrap at about 72 characters.
- **One logical change per commit.** Keep scaffolding, features, refactors and
  formatting in separate commits so the history tells the build story.
- Work on feature branches and merge to `main` through pull requests once CI
  exists. PR descriptions follow the same rules: what, why, how it was tested,
  and any metrics.

Example:

```
feat(web): add patient note intake form and demo disclaimer

Add a minimal landing page with a textarea for a pasted patient note
and a disabled "Find matching trials" button, since the match API does
not exist yet. The disclaimer lives in the root layout so it appears on
every screen, as the guardrails require.
```
