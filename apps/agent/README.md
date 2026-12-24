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

## Match

`POST /match` runs the whole pipeline on one patient note: parse it into a
profile (Claude), retrieve candidate trials (hybrid search in Qdrant), rerank
them (MedCPT on the Modal `Encoders` class), judge each criterion of the top
ten (Claude) and score them. It returns the trials best first, with each
criterion's verdict, plus the run's `run_id`, `timings_ms` per step and summed
token `usage`, and a `patient` summary (`age_months`, `sex`, `conditions`) the
web app uses to title a saved run. Synthetic or TREC notes only.

Every call needs `AGENT_TOKEN` as a bearer token (401 otherwise). A run that
takes longer than `MATCH_TIMEOUT_SECONDS` (default 90) returns 504, an empty
or oversized note 422, and a reply Claude could not finish 502. Note text is
never logged.

```bash
curl -X POST http://localhost:8000/match \
  -H "Authorization: Bearer $AGENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"note": "A 58-year-old woman has HER2-positive metastatic breast cancer."}'
```

A trial scores the share of its inclusion criteria the note shows are met,
minus 10 if any exclusion is met or any inclusion is not met, minus 0.01 per
unknown verdict. Override the weights with `SCORE_WEIGHTS` as JSON, for
example `SCORE_WEIGHTS='{"unknown_penalty": 0.02}'`.

## Warm

`POST /warm` (same bearer token) returns 202 at once and starts an `Encoders`
GPU container in the background, so a match that follows skips the T4 cold
start (about 38 s). The web app calls it when a user opens `/match`. An idle
container stays up for 5 minutes (`scaledown_window` in `modal_app.py`).

## Index status

`GET /index-status` (same bearer token) returns `{"refreshed_at": ...}`: the
newest `last_seen_at` in the live collection, which is when the last sync run
started fetching from CT.gov, or `null` for an empty index. The landing page
shows it, in the reader's timezone, as proof the index is current.

## Qdrant collection

Vectors from different models never share a collection. The embedding spec
(`encoders/embedding_spec.py`: the index model revisions plus
`TEXT_RECIPE_VERSION`) is hashed into the collection name, `trials_<hash>`,
and recorded in its metadata. Search reads the `trials` alias, which the
sync moves to a spec's collection once a complete run has filled it. Old
collections are never deleted.

Create the current spec's collection and its payload indexes on the Qdrant
at `QDRANT_URL` (the sync also does this itself). It is safe to rerun: it
only adds what is missing, and stops with an error rather than deleting a
collection whose shape or spec is wrong.

```bash
uv run python -m trialmatch_agent.qdrant.collection
```

## Encoders

Sparse vectors are BM25 (fastembed, CPU) and run anywhere. MedCPT (dense
vectors and the cross-encoder) runs in the `Encoders` GPU class on Modal; its
image adds the `gpu` dependency group (torch, transformers), which a plain
`uv sync` does not install. The first container downloads the pinned weights
into the `trialmatch-model-weights` Volume; later ones reuse them.

Check the GPU encoders end to end (768-d vectors, obvious match ranked first):

```bash
uv run modal run modal_app.py::smoke_test_encoders
```

To run MedCPT on CPU locally, add `--group gpu` to `uv run`.

## Index sync

`sync.py` fills the current spec's collection from ClinicalTrials.gov and
keeps it in sync. The first run is the backfill; later runs embed only new or
changed trials (by `content_hash`), refresh the rest, and delete trials that
stopped recruiting. The delete, and moving the `trials` alias to this
collection, happen only if the run fetched at least 95% of CT.gov's
`totalCount`. It is safe to rerun at any time, including after a crash.

Once deployed it runs daily at 06:00 UTC. Run it now with:

```bash
uv run modal run modal_app.py::sync
```

It reads every key from the `trialmatch-agent` Modal Secret and logs one JSON
summary line (fetched, new, updated, unchanged, deleted, sweep skipped).

## TREC eval index

The evals score the matcher against TREC Clinical Trials 2021 and 2022:
125 patient notes (topics) and their answer keys (qrels, graded 0 not
relevant, 1 excluded, 2 eligible). Every file is pinned by sha256. Print
them (downloaded once into `.cache/trec/`):

```bash
uv run python -m trialmatch_agent.evals.trec          # summary per year
uv run python -m trialmatch_agent.evals.trec 2021     # grade counts per topic
uv run python -m trialmatch_agent.evals.trec 2021 1   # one note and its judged trials
```

TREC judged trials from the April 2021 ClinicalTrials.gov snapshot, so the
evals search their own index of the 48,714 judged trials, not production's.
It runs in a Qdrant server (v1.20.3, as on Qdrant Cloud) inside the Modal
job, under production's collection name and `trials` alias, so the match
pipeline searches it unchanged. The `trialmatch-eval-index` Volume holds
`trec/` (topics, qrels), `snapshot/` (the CT.gov zips) and `qdrant/` (one
snapshot file per embedding spec).

```bash
MODAL_PROFILE=trialmatch uv run modal run modal_app.py::build_eval_index
MODAL_PROFILE=trialmatch uv run modal run modal_app.py::check_eval_index
```

The build downloads what the Volume lacks, embeds with the production sync
code on the `Encoders` GPU class, and replaces the snapshot file atomically,
so it is safe to rerun. The check restores the snapshot into a fresh Qdrant
and logs the point count and the top 10 trials for 2021 topic 1 with their
TREC grades.

## TREC eval

One command runs the first N TREC topics (by number) through the real
pipeline (`run_pipeline`: parse, retrieve, rerank, check, score) against the
restored eval index, then prints metrics, Claude cost and time:

```bash
MODAL_PROFILE=trialmatch uv run modal run modal_app.py::eval_trec --year 2021 --topics 10
```

Options: `--refresh` ignores cached Claude replies (and stores the new
ones), `--concurrency` sets how many topics run at once (default 2; at 4,
Claude's concurrent-request limit failed topics). The full run, with every
topic's rankings, is saved to
`.cache/evals/<run_id>.json`. A topic that fails is listed as a failure;
the others are still scored.

Metrics follow the TREC Clinical Trials conventions (ranx, linear-gain
nDCG with eligible 2, excluded 1; precision@10 and MRR count only eligible
trials):

- retrieval (50 RRF candidates): recall@50, nDCG@10, P@10
- rerank (top 10) and final (score order): nDCG@10, P@10; final adds MRR
- judged@10 and excluded@10: how much of the final top 10 TREC judged at
  all, and graded excluded
- checker: on final trials graded eligible or excluded, "not disqualified"
  against eligible, as accuracy, precision, recall and F1

Every Claude reply is cached on the eval Volume (`claude-cache/`), keyed by
the request body, path and beta header, so a rerun with unchanged prompts,
models, notes and trials costs no Claude tokens, while any change to them
misses. Cost is reported at list price for all calls (`list`) and for cache
misses only (`billed`); prices live in `evals/pricing.py`. ranx and its
numeric stack are in the `eval` dependency group, which only the eval image
and local dev install.

Measured on 2021 topics 1-10: $0.26 of Claude and 2.5 minutes uncached, $0
and 44 seconds with every answer cached. Two uncached runs of the same code
gave final nDCG@10 of 0.560 and 0.673, because fresh note parses change the
search queries too. Compare cached runs when you change search or rerank, and
run all 75 topics before trusting a prompt change.

### Run history and the GitHub workflow

Runs are saved to `private.eval_runs` in Supabase, one row per run with the
whole run as JSON. `evals/record.py` saves a run and prints, as Markdown, its
metrics next to the last run of the same config (year, topics, models,
candidates, collection) on `main`, plus the five most recent runs of that
config:

```bash
EVAL_DATABASE_URL=... uv run python -m trialmatch_agent.evals.record \
    .cache/evals/<run_id>.json --ref "$(git branch --show-current)"
```

The **TREC eval** workflow (`.github/workflows/eval.yml`, Actions tab, "Run
workflow") does both steps on any branch and writes the comparison to the
job summary; the run's JSON is attached as an artifact. Only the repository
owner can start it. It connects as `eval_recorder`, a role that can add and
read eval runs and nothing else.

One-time setup, after the migration has deployed:

1. In the Supabase SQL editor, give the role a password:
   `alter role eval_recorder with login password '<generated>';`
2. Add the repository secret `EVAL_DATABASE_URL`: the session pooler
   connection string (Connect, Session pooler) with the user
   `eval_recorder.<project ref>` and that password. GitHub runners have no
   IPv6, so the direct connection does not work.

## Checks

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

`uv run pytest` skips tests marked `live`, which call paid APIs with the keys
in `.env`. Run them on purpose with `uv run pytest -m live -s`. The
retrieval test also calls the deployed `Encoders` class, so the active Modal
profile must be the workspace the app is deployed to.

## Deploy

`.github/workflows/deploy-agent.yml` runs `modal deploy` on every push to
`main` that touches `apps/agent`, after the unit tests pass. It needs the
`MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` repository secrets, from a token for
the personal TrialMatch workspace. The deployed app scales to zero between
calls, and the daily sync cron only runs on a deployed app. To deploy by hand:

```bash
MODAL_PROFILE=trialmatch uv run modal deploy modal_app.py
```
