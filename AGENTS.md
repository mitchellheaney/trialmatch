# TrialMatch: agent guide

TrialMatch takes a patient note and returns a ranked list of clinical trials the
patient may qualify for, with a criterion-by-criterion explanation for each one.
It is a portfolio project for practising AI engineering: retrieval, ranking,
LLM agents, evals, caching, observability and async infrastructure.

## Repository layout

Monorepo. Only `apps/web` exists so far; the rest is planned.

| Path                  | What                                                     | Status   |
| --------------------- | -------------------------------------------------------- | -------- |
| `apps/web`            | Next.js (App Router) + TypeScript + Tailwind, on Vercel  | Started  |
| `services/api`        | FastAPI + LangGraph match API on Cloud Run               | Planned  |
| `services/worker`     | Eligibility checks, embeddings, PDF parsing on Cloud Run | Planned  |
| `evals/`              | ranx harness, TREC 2021/2022 evals                       | Planned  |
| `supabase/migrations` | Postgres schema, pgvector, hybrid search SQL             | Planned  |
| `infra/`              | GCP and deployment config                                | Planned  |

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

## Guardrails

- This is a demo, not medical advice. The disclaimer banner must stay visible on
  every screen.
- Only TREC and Synthea (synthetic) patients. Never real patient data.
- When there is no evidence for an eligibility criterion, the verdict is
  "unknown". The checker never guesses.
- Never commit secrets. `.env*` files are gitignored; keys live in Vercel,
  Supabase and GCP Secret Manager.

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
