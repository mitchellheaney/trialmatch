# Matcher

A signed-in user pastes a patient note at `/match` and gets about 10 recruiting trials, best fit first. Each trial shows its verdict, study link and score, and every criterion as met, not met or unknown with the evidence from the note.

## Sub-features

- `match-render` heading "Find trials for a patient", the note field and the "What happens next" steps.
- `match-pending` while a run is going, the button reads "Finding trials…" and is disabled, the note is read-only, and a status says it usually takes about a minute.
- `match-results` the heading "N trials ranked" takes focus. Each trial has a `clinicaltrials.gov/study/NCT…` link, a verdict badge (Meets, Excluded or Unknown), a score and its checklist. Only the first checklist starts open.
- `match-keeps-note` the note is still in the box after a run, and can be edited and run again.
- `match-errors` a blank or over-long note, a used-up hourly limit, a timeout and an unavailable agent each show a message in an alert.
- `match-disclaimers` the banner and the in-form disclaimer are both present.

## How to get to it (user POV)

- "Find trials" in the app header when signed in.
- A known user's default landing after log in.
- The landing CTA after signing up (via `?next=/match`, for known users).
- Signed-out users are sent to log in first.

## Driving it with tm

Preconditions:

- Baseline. The journey seeds and logs in a known user.
- The agent at `AGENT_URL` is up, and the `match` rate-limit migration is applied.
- **Each run makes one paid agent call.** Run it once per change, not in a loop.

- **Render.** Run `$T drive match`. URL is `/match` and the level-1 heading reads "Find trials for a patient"; the banner is visible.
- **Submit.** It fills the textbox labelled "Source document · patient note" with a synthetic note and chooses "Find matching trials". The button is disabled, the note is read-only and the status says "about a minute".
- **Results.** It waits up to 120 seconds for the heading "N trials ranked", which has focus. Every trial has an NCT link and a verdict badge. The first checklist is open and has a verdict for each criterion.
- **Proof.** `match/01..03-*.png`, their ARIA snapshots, and the trial list and rate-limit row in `steps.md`.

## Gotchas

- Which trials come back, and their verdicts, change with the nightly trial sync and the model. Assert the shape, never a specific trial.
- A blank note (whitespace) reaches the server's validation. The browser's `required` check blocks an empty one. Neither calls the agent or uses up a run.
- The limit is 10 runs an hour per user, in fixed clock hours. Each journey seeds a new user, so it never reaches the limit.
- `match-errors` is not in the journey. The blank-note case is free to prove in a `tm py` script; the others are covered by `apps/web/src/server/api/routers/match.test.ts`.
- Only synthetic or TREC notes. Never paste anything resembling a real patient record.
