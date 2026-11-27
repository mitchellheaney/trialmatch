# TrialMatch: agent guide

TrialMatch takes a patient note and returns a ranked list of clinical trials the
patient may qualify for, with a criterion-by-criterion explanation for each one.
It is a portfolio project for practising AI engineering: retrieval, ranking,
LLM agents, evals, caching, observability and async infrastructure.

## Repository layout

Monorepo. `apps/web` and an `apps/agent` skeleton exist; the rest is planned.

| Path                  | What                                                          | Status  |
| --------------------- | ------------------------------------------------------------- | ------- |
| `apps/web`            | Next.js (App Router) + TypeScript + Tailwind, on Vercel       | Started |
| `apps/agent`          | Python FastAPI + LangGraph agent service, on Modal            | Started |
| `evals/`              | ranx harness, TREC 2021/2022 evals (imports `apps/agent`)     | Planned |
| `supabase/migrations` | Postgres schema, pgvector, hybrid search SQL                  | Planned |

How it fits together: the browser talks to `apps/web`. Its route handlers check
the Supabase session and call `apps/agent` over HTTP (`AGENT_URL`). The agent
runs the long matching pipeline on Modal (including GPU embedder and reranker
functions in the same Modal app), writes progress to Supabase, and the browser
follows along over Supabase Realtime.

### Package manager: pnpm only

The JavaScript side is a pnpm workspace (`pnpm-workspace.yaml` at the root,
version pinned by `packageManager` in the root `package.json`). Do not use
`npm` or `yarn`, and never commit a `package-lock.json` or `yarn.lock`; the
only lockfile is the root `pnpm-lock.yaml`.

- Install everything: `pnpm install` (from the repo root)
- Run the web app: `pnpm dev`
- Add a dependency to the web app: `pnpm --filter @trialmatch/web add <pkg>`
  (`add -D` for dev dependencies)
- Before committing web changes, run `pnpm lint` and `pnpm build` from the root.

### Python: uv only

`apps/agent` is a uv project (`pyproject.toml` + `uv.lock`, Python pinned in
`.python-version`). It is not part of the pnpm workspace. Do not use `pip` or
commit a `requirements.txt`. Run these from `apps/agent`:

- Install: `uv sync`
- Run locally: `uv run uvicorn trialmatch_agent.api:app --reload --port 8000`
- Run on Modal with a dev URL: `uv run modal serve modal_app.py`
- Add a dependency: `uv add <pkg>` (`uv add --dev` for dev tools)
- Before committing agent changes, run `uv run ruff check .`,
  `uv run ruff format --check .` and `uv run pytest`.

## Code conventions

### Web (`apps/web`)

- React components use PascalCase for both the component and its file:
  `VerdictBadge` lives in `src/components/ui/VerdictBadge.tsx`. One exported
  component per file, named exactly like the file. Import with the same casing
  (`@/components/ui/VerdictBadge`); macOS is case-insensitive but Linux CI and
  Vercel are not.
- Next.js route files keep the names the framework requires (`page.tsx`,
  `layout.tsx`, `route.ts`, ...). Non-component modules such as helpers and
  hooks use lowercase or camelCase (`src/lib/cn.ts`).
- Style with Tailwind utilities on the semantic tokens defined in
  `src/app/globals.css` (`bg-surface`, `text-muted`, `text-eligible`, ...), not
  raw palette colours, and combine classes with `cn()` from `@/lib/cn`.

## Guardrails

- This is a demo, not medical advice. The disclaimer banner must stay visible on
  every screen.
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
