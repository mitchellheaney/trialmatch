# Matcher form

The `/match` screen takes a pasted patient note. The matching pipeline is not connected yet, so the form shows the note field, a disabled "Find matching trials" button and a status saying matching is not connected.

## Sub-features

- `match-render` heading "Find trials for a patient", the note field and the "What happens next" steps.
- `match-disabled` "Find matching trials" stays disabled after a note is typed; the status reads "Matching is not connected yet".
- `match-disclaimers` the banner and the in-form disclaimer are both present.

## How to get to it (user POV)

- "Find trials" in the app header when signed in.
- A known user's default landing after log in.
- The landing CTA after signing up (via `?next=/match`, for known users).

## Driving it with tm

Preconditions:

- Baseline. The journey seeds and logs in a known user.

- **Render.** Run `$T drive match`. URL is `/match` and the level-1 heading reads "Find trials for a patient"; the banner is visible.
- **Note.** It fills the textbox labelled "Source document · patient note" with a synthetic note.
- **Disabled.** The button "Find matching trials" is disabled and `#match-status` reads "Matching is not connected yet". `main` contains "Demonstration product, not medical advice."
- **Proof.** `match/01-*.png` and its ARIA snapshot.

## Gotchas

- When the pipeline is wired up, this file and `journey_match` must change: the disabled assertion will (correctly) start failing.
- Only synthetic or TREC notes. Never paste anything resembling a real patient record.
