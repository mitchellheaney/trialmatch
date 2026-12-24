/**
 * The one example screening on the landing page. The patient is synthetic
 * and the trial is illustrative: no real person, and no real trial is
 * claimed to have these exact criteria.
 */

import type { CriterionKind, Verdict } from "~/lib/screening";

/** Plain text, or a phrase the checker quotes as evidence for criterion `row`. */
export type NoteSegment = string | { mark: string; row: number };

export type ExampleCriterion = {
  kind: CriterionKind;
  text: string;
  verdict: Verdict;
  /** The quoted line of the note behind the verdict, or what is missing. */
  evidence: string;
  /** Plain-language outcome, e.g. "Doesn't exclude" or "Request brain MRI". */
  outcome: string;
};

/** The note as typed into the demo, with the phrases the checker quotes marked. */
export const exampleNote: NoteSegment[] = [
  { mark: "58-year-old", row: 0 },
  " woman. ",
  { mark: "Stage IIIB NSCLC", row: 1 },
  ", adenocarcinoma; EGFR and ALK negative, PD-L1 high. ",
  { mark: "Progressed after carboplatin/pemetrexed", row: 2 },
  " ×4 cycles. ",
  { mark: "No immunotherapy to date", row: 3 },
  ". ECOG 1. Creatinine 0.9 mg/dL.",
];

export const exampleTrial =
  "Phase 2 · PD-1 inhibitor + chemotherapy after platinum doublet";

export const exampleCriteria: ExampleCriterion[] = [
  {
    kind: "inclusion",
    text: "Age 18 or older",
    verdict: "met",
    evidence: "“58-year-old woman”",
    outcome: "Meets",
  },
  {
    kind: "inclusion",
    text: "Stage IIIB–IV non-small cell lung cancer",
    verdict: "met",
    evidence: "“Stage IIIB NSCLC”",
    outcome: "Meets",
  },
  {
    kind: "inclusion",
    text: "Progression after one platinum-based regimen",
    verdict: "met",
    evidence: "“Progressed after carboplatin/pemetrexed”",
    outcome: "Meets",
  },
  {
    kind: "exclusion",
    text: "Prior PD-1 or PD-L1 therapy",
    verdict: "not-met",
    evidence: "“No immunotherapy to date”",
    outcome: "Doesn’t exclude",
  },
  {
    kind: "exclusion",
    text: "Untreated brain metastases",
    verdict: "unknown",
    evidence: "No brain imaging in the note",
    outcome: "Request brain MRI",
  },
];

export const exampleResult = "Possible match · 1 item to confirm";
