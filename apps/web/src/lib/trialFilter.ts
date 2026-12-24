import {
  type CriterionKind,
  type TrialVerdict,
  trialVerdict,
  type Verdict,
} from "~/lib/screening";

type ScoredTrial = {
  score: number;
  criteria: { kind: CriterionKind; verdict: Verdict }[];
};

/** A trial with the rank and verdict it has in the full, unfiltered list. */
export type RankedEntry<T extends ScoredTrial> = {
  trial: T;
  rank: number;
  verdict: TrialVerdict;
};

/** Which trials to show: those with one of `verdicts`, scoring at least `minScore`. */
export type TrialFilter = {
  verdicts: ReadonlySet<TrialVerdict>;
  /** Null shows every score, including the negative ones of excluded trials. */
  minScore: number | null;
};

/** Best to worst, the order the filter offers them in. */
export const TRIAL_VERDICTS: readonly TrialVerdict[] = [
  "eligible",
  "unknown",
  "excluded",
];

export const NO_FILTER: TrialFilter = {
  verdicts: new Set(TRIAL_VERDICTS),
  minScore: null,
};

/** Numbers each trial by its place in the full list and works out its verdict. */
export function rankTrials<T extends ScoredTrial>(
  trials: T[],
): RankedEntry<T>[] {
  return trials.map((trial, i) => ({
    trial,
    rank: i + 1,
    verdict: trialVerdict(trial.criteria),
  }));
}

/** The entries the filter lets through, in rank order, ranks unchanged. */
export function filterTrials<T extends ScoredTrial>(
  entries: RankedEntry<T>[],
  { verdicts, minScore }: TrialFilter,
): RankedEntry<T>[] {
  return entries.filter(
    ({ trial, verdict }) =>
      verdicts.has(verdict) && (minScore === null || trial.score >= minScore),
  );
}

/** How many entries have each verdict, for the filter's counts. */
export function countByVerdict(
  entries: { verdict: TrialVerdict }[],
): Record<TrialVerdict, number> {
  const counts: Record<TrialVerdict, number> = {
    eligible: 0,
    unknown: 0,
    excluded: 0,
  };
  for (const { verdict } of entries) counts[verdict]++;
  return counts;
}

/** Whether the filter hides anything that NO_FILTER would show. */
export function isFiltering({ verdicts, minScore }: TrialFilter): boolean {
  return minScore !== null || verdicts.size < TRIAL_VERDICTS.length;
}

/**
 * The minimum score typed into the filter: blank or not a number means no
 * minimum, anything else is clamped to the score's 0 to 1 range.
 */
export function parseMinScore(raw: string): number | null {
  if (raw.trim() === "") return null;
  const value = Number(raw);
  if (!Number.isFinite(value)) return null;
  return Math.min(1, Math.max(0, value));
}
