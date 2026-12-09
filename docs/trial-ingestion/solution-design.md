# Trial ingestion: solution design

## Purpose

Keep a searchable copy of every recruiting clinical trial (~65,000), refreshed
daily from ClinicalTrials.gov, so a patient note can be matched in seconds.
ClinicalTrials.gov is never called at match time and never receives patient
data.

```mermaid
flowchart TB
    CTG[(ClinicalTrials.gov)]
    NOTE([Patient note])
    subgraph Modal
        direction TB
        SYNC[Daily sync job]
        MATCH[Match service]
        ENC[Encoders on GPU<br/>MedCPT + BM25]
    end
    Q[(Qdrant<br/>trials alias -> live collection)]
    LLM[Claude]

    CTG -- recruiting trials, daily --> SYNC
    NOTE --> MATCH
    SYNC <-- text / vectors --> ENC
    MATCH <-- queries, rerank / scores --> ENC
    SYNC -- upsert / delete --> Q
    MATCH -- filtered hybrid search --> Q
    MATCH -- parse note, check criteria --> LLM
```

## Stored trial

One Qdrant point per trial, ID derived from the NCT ID, so rewrites overwrite
and never duplicate.

| Part    | Contents                                                                                                         |
| ------- | ---------------------------------------------------------------------------------------------------------------- |
| Vectors | `dense` (MedCPT, 768 numbers: meaning) and `bm25` (sparse: exact terms like "EGFR")                              |
| Payload | Title, conditions, interventions, summary, full eligibility text, age range, sex, `content_hash`, `last_seen_at` |
| Indexes | Age range, sex, `last_seen_at`, for filtering                                                                    |

Vectors are built from title, conditions, interventions and summary only.
Eligibility text is stored but not embedded: exclusions would attract the
wrong patients, and it overflows MedCPT's 512-token limit. It is checked
criterion by criterion at match time instead.

## Daily sync

Fetch everything (cheap), embed only what changed (expensive). The first run
is the same job against an empty collection, so everything is new.

```mermaid
flowchart TD
    A[Fetch all recruiting trials] --> D{content_hash vs stored}
    D -- new / changed --> E[Embed + write]
    D -- unchanged --> G[Update last_seen_at only]
    E & G --> H{"Fetched ≥ 95% of<br/>the API's count?"}
    H -- yes --> I[Delete trials not seen this run]
    H -- no --> J[Delete nothing, log error]
```

- **Closed trials** simply stop appearing in the API, so anything not stamped
  this run is deleted.
- **The 95% guard** stops a broken fetch from deleting live trials. A skipped
  delete is caught up the next day.
- **Crash-safe.** Re-running converges to the same state; already-written
  trials match their hash and are not re-embedded.

## Changing the embedding model

Notes and trials must be embedded by the same models, or scores are
meaningless. So a model change never happens in place.

- The **embedding spec** (encoder versions + text recipe version) is hashed
  into the collection name, e.g. `trials_3f9a1c`. `trials` is an alias to the
  live one.
- **Merging a spec change is the trigger.** The next cron run builds the new
  collection from empty, which re-embeds every trial with no special code.

```mermaid
flowchart TD
    A[Cron starts] --> B{"trials_&lt;spec&gt; exists?"}
    B -- no --> C[Create empty]
    B -- yes --> S
    C --> S[Normal daily sync into it]
    S --> F{"Alias already<br/>points at it?"}
    F -- yes --> Z[Done]
    F -- no --> G{Complete?}
    G -- yes --> H[Move alias, keep old collection frozen]
    G -- no --> I[Leave alias, next run resumes]
```

- **Notes follow the index.** The match service embeds each note with the
  spec of the collection the alias points at, so notes and trials switch
  together when the alias moves.
- **Old collections are never deleted**, for lineage and model comparisons.
  Rollback = revert the merge; the next run catches the old collection up and
  moves the alias back.
- **Cost:** each collection is roughly 0.5–1 GB (estimate), so keeping them
  needs more than Qdrant's free 1 GB tier.

## How a patient note uses it

```mermaid
flowchart TD
    N([Patient note]) --> P[Claude parses age, sex, conditions, search phrases]
    P --> F[Filter on age + sex, inside the search]
    F --> S[Hybrid search dense + BM25, merged with RRF]
    S -->|top 50| R[Cross-encoder rerank]
    R -->|top 10| X[Split eligibility into inclusion / exclusion rules]
    X --> C[Claude marks each rule met / not met / unknown, with a quote]
    C --> SC[Score and sort]
```

- **Filter** only on structured fields. A missing trial limit means no limit;
  an unknown patient value skips that condition.
- **Verdicts** need a quote from the note, verified in code; otherwise
  `unknown`.
- **Score:** a met exclusion sinks the trial; met inclusions raise it; each
  `unknown` costs a little.

## Known limits

- Exclusions are checked only on the final 10, so fewer than 10 good matches
  can remain.
- Biomarkers named only in eligibility don't help search. Candidate fix: add
  inclusion rules to the BM25 text, kept only if evals improve.
- No location filter yet.
