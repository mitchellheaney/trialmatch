# TrialMatch

Paste a patient note and get back the recruiting clinical trials the patient
may qualify for. Each trial is ranked and comes with a criterion-by-criterion
eligibility check, and every verdict quotes its evidence from the note.

**Live demo:** https://trialmatch-peach.vercel.app

> Portfolio project, not medical advice. It only ever sees synthetic (Synthea)
> and public benchmark (TREC) patients.

## Why it matters

Finding eligible patients is one of the slowest parts of running a clinical
trial, and most of it is manual screening. A research nurse reads a chart
against dozens of inclusion and exclusion criteria, for every trial and every
patient. TrialMatch turns that into a shortlist the screener can check: about
ten trials, best fit first, each criterion marked **met**, **not met** or
**unknown**, with the sentence from the note that decides it.

The design goal is _defensible_ output, not just plausible output:

- **No evidence, no verdict.** If the note does not address a criterion, the
  answer is "unknown". The model is told never to infer from silence, and the
  server enforces it (see below).
- **Measured, not asserted.** Every stage is scored against NIST's
  expert-graded TREC Clinical Trials labels.

## How it works

```mermaid
flowchart LR
  N[Patient note] --> P["1 Parse<br/>Claude Opus 5.5<br/>structured profile + queries"]
  P --> R["2 Retrieve<br/>Qdrant hybrid search<br/>BM25 + MedCPT, RRF, age/sex filter<br/>50 candidates"]
  R --> X["3 Rerank<br/>MedCPT cross-encoder<br/>Modal T4 GPU<br/>top 10"]
  X --> C["4 Check<br/>Claude Haiku 5.5<br/>one verdict per criterion<br/>evidence verified"]
  C --> S["5 Score<br/>deterministic rule<br/>ranked trials"]
  CT[(ClinicalTrials.gov<br/>daily sync)] -.-> R
```

1. **Parse.** Claude reads the note into a typed `PatientProfile` (age, sex,
   conditions, key findings) plus three to five search queries, each covering
   one facet of the patient.
2. **Retrieve.** Each query is embedded twice, as BM25 (lexical) and as MedCPT
   (dense, biomedical). Qdrant fuses every ranked list with Reciprocal Rank
   Fusion. Age and sex are hard payload filters pushed into each prefetch, so
   ineligible trials never use up candidate slots.
3. **Rerank.** The MedCPT cross-encoder rescores the 50 candidates. A trial
   takes its _best_ query score rather than the mean, so a strong match on one
   facet isn't diluted by the facets it ignores.
4. **Check.** Each trial's eligibility text is split into numbered inclusion
   and exclusion criteria. Claude judges every criterion against the note,
   which is split into numbered sentences, and cites the sentence IDs and a
   verbatim quote.
5. **Score.** The score is plain arithmetic, not a model call: the share of
   inclusions met, minus 10 if any verdict disqualifies the patient, minus 0.01
   per unknown. A disqualified trial always ranks below a qualifying one, and
   among qualifying trials the better-evidenced one comes first.

## Results

Baseline on TREC Clinical Trials 2021, topics 1 to 10. The eval runs the
production pipeline against an index of the 48,714 trials TREC judged.

| Stage          | nDCG@10 | P@10 | Other          |
| -------------- | ------- | ---- | -------------- |
| Retrieve (RRF) | 0.624   | 0.40 | recall@50 0.26 |
| Rerank         | 0.613   | 0.44 |                |
| Final (scored) | 0.673   | 0.44 | MRR 0.90       |

Eligibility checker, on final trials TREC graded eligible or excluded:
accuracy 0.71, precision 0.74, recall 0.73.

How far to trust these numbers: it is 10 topics, and two uncached runs of the
same commit scored 0.560 and 0.673 final nDCG@10. A fresh note parse changes
the search queries too. The 75-topic run is the next step before any prompt
change counts as an improvement.

## Key AI engineering decisions

- **Right-sized models per stage.** Parsing runs once per note and shapes
  everything downstream, so it uses Opus. Checking runs about ten trials times
  dozens of criteria per note, so it uses Haiku at low effort. Haiku falls back
  to Sonnet when it refuses or returns an incomplete set of verdicts.
- **Structured outputs everywhere.** Every Claude call is constrained to a JSON
  schema generated from a Pydantic model and validated on the way back. No
  regex parsing of prose.
- **Grounding is enforced in code, not trusted from the prompt.** The server
  checks that every cited sentence ID exists and that the quote appears
  verbatim in those sentences. A verdict that fails the check is downgraded to
  "unknown" and logged.
- **Prompt caching.** The numbered note goes first in every check call with a
  cache breakpoint, so the ten-plus parallel calls for one match share one
  cached prefix.
- **Latency by fan-out.** A match waits for its slowest call, so long trials
  are split into parallel calls of at most 40 criteria.
- **Hybrid retrieval with domain models.** BM25 catches exact drug names and
  biomarkers (HER2, EGFR) that dense vectors blur. MedCPT, trained on PubMed
  search logs, catches paraphrase. RRF combines them without tuning weights.
- **Evals that test the real thing.** The evals live beside the pipeline and
  import the same code. They run on the same Modal GPU class and search a
  Qdrant restored under production's collection alias, so nothing is
  reimplemented for the benchmark. Each stage (retrieve, rerank, final, checker)
  is scored separately, which shows where quality is lost.
- **Deterministic eval reruns.** Claude replies are cached on a Modal Volume,
  keyed by the exact request. Changing search or rerank makes no new Claude
  calls and isolates the change. Changing a prompt or model misses the cache by design.

## System design decisions

- **Two services, split by runtime.** The web app (Next.js on Vercel) owns
  auth, data and the UI. The agent (FastAPI on Modal) owns the Python ML
  stack and the GPUs. They talk over HTTP with a bearer token. Vercel never
  loads torch, and Modal never handles user sessions.
- **GPU cold starts are hidden.** Opening `/match` fires a rate-limited
  `POST /warm` that boots the T4 in the background while the user types. That
  takes the cold start (about 38 s) off the critical path. Containers scale to
  zero after five idle minutes.
- **Safe index rebuilds.** The collection name is a hash of the embedding spec
  (model revisions plus the text recipe), so vectors from two models never mix.
  Search reads an alias that moves to a new collection only once a full sync
  has filled it.
- **The daily sync is idempotent and fails safe.** A Modal cron pulls
  recruiting trials from the ClinicalTrials.gov API. It re-embeds only trials
  whose content hash changed, and it deletes trials that stopped recruiting only
  if it fetched at least 95% of the trials the API reports. Rerunning after a
  crash is safe.
- **Exact-match result cache.** Results are keyed by the SHA-256 of the note,
  last 24 hours, and expire when the trial index refreshes. Matching is exact on
  purpose: two similar notes can differ in the one fact that decides
  eligibility. Only the hash is stored, never the note.
- **Rate limits in Postgres.** Per-user rate limits (10 matches and 20 GPU
  warm-ups an hour) are a `security definer` function in a `private` schema.
  This needs no extra service such as Redis. Supabase Auth rate-limits sign-in
  per IP on its own.
- **Defence in depth on data access.** Kysely connects as the owner and
  bypasses RLS, so every query filters on the signed-in user. RLS is still on
  for every table, so the Supabase Data API and Realtime stay closed. The
  server verifies the JWT claims and never trusts the client session.
- **Explicit time budgets.** The agent times out at 90 s and the web call at
  110 s, inside the route's 120 s `maxDuration` on Vercel. Each failure maps to a typed error the
  UI can explain.
- **Observability without patient text.** Every step logs one JSON line with its
  duration, token usage and model. A match returns `timings_ms` and `usage`. The
  note text and quotes are never logged.
- **Schema as the source of truth.** SQL migrations own the schema, because it
  needs RLS, triggers and roles. Kysely types are generated from the migrated
  database. Migrations deploy on merge and must be backwards compatible with
  the code that is live.

## Tech stack

| Layer     | Choice                                                               |
| --------- | -------------------------------------------------------------------- |
| Web       | Next.js 16 (App Router), React, tRPC, TanStack Query, Tailwind v4    |
| Data      | Supabase Postgres, Kysely, SQL migrations, pgTAP                     |
| Auth      | Supabase Auth (Google Identity Services, email and password)         |
| Agent     | Python 3.13, FastAPI, Pydantic, Anthropic SDK, uv                    |
| LLMs      | Claude Opus 5.5 (parse), Haiku 5.5 (check), Sonnet 5.5 (fallback)    |
| Retrieval | Qdrant (hybrid dense and sparse), fastembed BM25, MedCPT             |
| Compute   | Modal (API, T4 GPU encoders, daily sync cron, eval jobs)             |
| Evals     | TREC Clinical Trials 2021/2022, ranx, runs stored in Postgres        |
| CI/CD     | GitHub Actions; Vercel, Modal and Supabase deploy on merge to `main` |

## Repository layout

```
apps/web               Next.js app: landing page, /match, /history, auth, account
apps/agent             FastAPI agent: parse, retrieve, rerank, check, score
  src/.../evals        TREC harness, metrics, run recording (never imported by prod)
  modal_app.py         API, GPU encoders, sync cron, eval jobs
supabase/migrations    schema, RLS, rate limits, match history, eval runs
.github/workflows      CI, deploys, owner-only TREC eval
```

## Quality bar

- Strict mypy, ruff, pytest. Tests that call live APIs are opt-in (`-m live`).
- ESLint, Prettier, TypeScript, Vitest for server logic.
- pgTAP tests for RLS policies, roles and rate limits, run against a fresh
  Postgres with every migration applied.
- CI runs all of it on every pull request. There is one branch and one PR per
  change, and the history uses Conventional Commits with the reason in each
  body.
