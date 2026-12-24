/**
 * What the wait screen says while a match runs. match.run reports no
 * progress until it returns, so the lines describe what a run does, in
 * pipeline order at a rough pace; none claims a stage is done. Every number
 * comes from apps/agent (note.py, retrieve.py, rerank.py,
 * eligibility_criteria.py, score.py) or the trial index.
 */

/** How long each pipeline line stays up. The stage timings are unmeasured. */
export const STAGE_MS = 5_000;

/** How long each criterion-check line stays up, so repeats need a slow run. */
export const CHECK_MS = 6_000;

/** After this, the expectation line stops promising "about a minute". */
export const SLOW_AFTER_MS = 75_000;

/** Shown once, in order: parse the note, retrieve, rerank. */
const STAGED = [
  "Reading the note for age, sex and conditions",
  "Writing 3 to 5 search queries from the note",
  "Searching about 65,000 recruiting trials",
  "Searching by meaning and by keyword, then merging",
  "Leaving out trials closed to this age or sex",
  "Re-ranking the closest 50 to keep the best 10",
] as const;

/** Repeated while the criteria are checked, the longest stage. */
const CHECKING = [
  "Checking every criterion of the top 10 trials",
  "Each criterion is met, not met or unknown",
  "When the note is silent, the verdict is unknown",
  "Met and not met verdicts quote the note exactly",
  "Each call checks up to 40 criteria of a trial",
  "Trials rank by the share of inclusion criteria met",
  "Trials that rule the patient out rank last",
  "Each unknown verdict costs a trial a little score",
  "Trials sync daily from ClinicalTrials.gov",
  "Finished runs are saved to your history",
] as const;

/** Every line the wait screen can show, for checks on length and wrapping. */
export const PROGRESS_LINES: readonly string[] = [...STAGED, ...CHECKING];

/** Shown from the moment the run is saved until its page opens. */
export const OPENING_LINE = "Saved to your history. Opening the ranked trials…";

/** Which line is up after elapsedMs: 0 for the first, counting up. */
export function lineSlot(elapsedMs: number): number {
  const checking = elapsedMs - STAGED.length * STAGE_MS;
  return checking < 0
    ? Math.max(0, Math.floor(elapsedMs / STAGE_MS))
    : STAGED.length + Math.floor(checking / CHECK_MS);
}

/** The text of line slot: the staged lines once, then the checking lines on repeat. */
export function lineAt(slot: number): string {
  return slot < STAGED.length
    ? STAGED[slot]
    : CHECKING[(slot - STAGED.length) % CHECKING.length];
}

/** The note under the line: a calm estimate, honest once the run runs long. */
export function expectation(elapsedMs: number): string {
  return elapsedMs < SLOW_AFTER_MS
    ? "Usually about a minute"
    : "Taking longer than usual";
}

/** Elapsed time as m:ss, such as 0:42 or 1:05. */
export function formatElapsed(elapsedMs: number): string {
  const seconds = Math.max(0, Math.floor(elapsedMs / 1000));
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}
