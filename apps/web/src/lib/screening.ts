/** Whether the note shows a criterion is met; unknown when it says nothing. */
export type Verdict = "met" | "not-met" | "unknown";

/** The eligibility section a criterion came from; unknown if the trial gave none. */
export type CriterionKind = "inclusion" | "exclusion" | "unknown";

/** What one judged criterion does to the patient's chance of joining. */
export type Effect = "favours" | "rules-out" | "open";

/** The overall verdict for one trial. */
export type TrialVerdict = "eligible" | "excluded" | "unknown";

/** The word printed for a trial's overall verdict, on its badge and filter. */
export const TRIAL_VERDICT_LABELS: Record<TrialVerdict, string> = {
  eligible: "Meets",
  excluded: "Excluded",
  unknown: "Unknown",
};

type JudgedCriterion = { kind: CriterionKind; verdict: Verdict };

/**
 * Exclusions read the other way round: "met" means the patient is excluded.
 * Without a section we cannot tell which way a verdict counts, so it stays
 * open.
 */
const EFFECTS: Record<CriterionKind, Record<Verdict, Effect>> = {
  inclusion: { met: "favours", "not-met": "rules-out", unknown: "open" },
  exclusion: { met: "rules-out", "not-met": "favours", unknown: "open" },
  unknown: { met: "open", "not-met": "open", unknown: "open" },
};

/** What a criterion's verdict means for the patient. */
export function effectOf({ kind, verdict }: JudgedCriterion): Effect {
  return EFFECTS[kind][verdict];
}

/** A trial's overall verdict. Eligible only if every criterion is settled. */
export function trialVerdict(criteria: JudgedCriterion[]): TrialVerdict {
  const effects = criteria.map(effectOf);
  if (effects.includes("rules-out")) return "excluded";
  if (effects.length === 0 || effects.includes("open")) return "unknown";
  return "eligible";
}
