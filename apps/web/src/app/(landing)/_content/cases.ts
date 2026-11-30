/**
 * Example screenings shown on the landing page. Every patient here is
 * synthetic and every trial is illustrative: no real people, and no real
 * trial is claimed to have these exact criteria.
 */

export type Verdict = "met" | "not-met" | "unknown";

export type Criterion = {
  /** I1, I2 for inclusion; E1, E2 for exclusion. */
  code: string;
  kind: "inclusion" | "exclusion";
  text: string;
  verdict: Verdict;
  /** The quoted line of the note behind the verdict, or what is missing. */
  evidence: string;
  /** Plain-language outcome, e.g. "Doesn't exclude" or "Request brain MRI". */
  outcome: string;
};

/** Plain text, or a phrase the checker quotes as evidence for criterion `row`. */
export type NoteSegment = string | { mark: string; row: number };

export type CaseFile = {
  id: string;
  /** Tab label: who is screening. */
  screener: string;
  condition: string;
  trial: string;
  /** The note, with the phrases the checker quotes marked. */
  note: NoteSegment[];
  criteria: Criterion[];
  result: string;
};

export const verdictLabel: Record<Verdict, string> = {
  met: "Met",
  "not-met": "Not met",
  unknown: "Unknown",
};

export const heroCase: CaseFile = {
  id: "nsclc",
  screener: "Oncology nurse navigator",
  condition: "Non-small cell lung cancer, second line",
  trial: "Phase 2 · PD-1 inhibitor + chemotherapy after platinum doublet",
  note: [
    { mark: "58-year-old", row: 0 },
    " woman. ",
    { mark: "Stage IIIB NSCLC", row: 1 },
    ", adenocarcinoma; EGFR and ALK negative, PD-L1 high. ",
    { mark: "Progressed after carboplatin/pemetrexed", row: 2 },
    " ×4 cycles. ",
    { mark: "No immunotherapy to date", row: 3 },
    ". ECOG 1. Creatinine 0.9 mg/dL.",
  ],
  criteria: [
    {
      code: "I1",
      kind: "inclusion",
      text: "Age 18 or older",
      verdict: "met",
      evidence: "“58-year-old woman”",
      outcome: "Meets",
    },
    {
      code: "I2",
      kind: "inclusion",
      text: "Stage IIIB–IV non-small cell lung cancer",
      verdict: "met",
      evidence: "“Stage IIIB NSCLC, adenocarcinoma”",
      outcome: "Meets",
    },
    {
      code: "I3",
      kind: "inclusion",
      text: "Progression after one platinum-based regimen",
      verdict: "met",
      evidence: "“Progressed after carboplatin/pemetrexed”",
      outcome: "Meets",
    },
    {
      code: "E1",
      kind: "exclusion",
      text: "Prior PD-1 or PD-L1 therapy",
      verdict: "not-met",
      evidence: "“No immunotherapy to date”",
      outcome: "Doesn’t exclude",
    },
    {
      code: "E2",
      kind: "exclusion",
      text: "Untreated brain metastases",
      verdict: "unknown",
      evidence: "No brain imaging in the note",
      outcome: "Request brain MRI",
    },
  ],
  result: "Possible match · 1 item to confirm",
};

export const caseFiles: CaseFile[] = [
  heroCase,
  {
    id: "ckd",
    screener: "Nephrology research coordinator",
    condition: "Type 2 diabetes with CKD stage 3b",
    trial: "Phase 3 · kidney outcomes in diabetic kidney disease",
    note: [
      "64-year-old man, ",
      { mark: "type 2 diabetes", row: 0 },
      " for 12 years. ",
      { mark: "eGFR 38", row: 1 },
      " (Mar 2026), UACR 410 mg/g. ",
      { mark: "On metformin and lisinopril only", row: 3 },
      ". ",
      { mark: "No dialysis or transplant", row: 2 },
      ".",
    ],
    criteria: [
      {
        code: "I1",
        kind: "inclusion",
        text: "Type 2 diabetes mellitus",
        verdict: "met",
        evidence: "“type 2 diabetes for 12 years”",
        outcome: "Meets",
      },
      {
        code: "I2",
        kind: "inclusion",
        text: "eGFR 25–60 mL/min/1.73m²",
        verdict: "met",
        evidence: "“eGFR 38 (Mar 2026)”",
        outcome: "Meets",
      },
      {
        code: "E1",
        kind: "exclusion",
        text: "Current dialysis or kidney transplant",
        verdict: "not-met",
        evidence: "“No dialysis or transplant”",
        outcome: "Doesn’t exclude",
      },
      {
        code: "E2",
        kind: "exclusion",
        text: "SGLT2 inhibitor in the last 8 weeks",
        verdict: "not-met",
        evidence: "“On metformin and lisinopril only”",
        outcome: "Doesn’t exclude",
      },
    ],
    result: "Possible match · refer to study team",
  },
  {
    id: "ball",
    screener: "Paediatric oncology fellow",
    condition: "Relapsed B-cell acute lymphoblastic leukaemia",
    trial: "Phase 1/2 · CD19-directed CAR-T for relapsed B-ALL",
    note: [
      { mark: "9-year-old", row: 0 },
      " girl. B-ALL diagnosed age 6, ",
      { mark: "relapse confirmed on marrow", row: 1 },
      " Oct 2026, 18 months after therapy ended. Prior blinatumomab: none. ",
      { mark: "No flow cytometry report attached", row: 2 },
      ".",
    ],
    criteria: [
      {
        code: "I1",
        kind: "inclusion",
        text: "Age 1 to 25 years",
        verdict: "met",
        evidence: "“9-year-old girl”",
        outcome: "Meets",
      },
      {
        code: "I2",
        kind: "inclusion",
        text: "Relapsed or refractory B-ALL",
        verdict: "met",
        evidence: "“relapse confirmed on marrow”",
        outcome: "Meets",
      },
      {
        code: "I3",
        kind: "inclusion",
        text: "CD19-positive disease at relapse",
        verdict: "unknown",
        evidence: "No flow cytometry in the note",
        outcome: "Request relapse flow cytometry",
      },
    ],
    result: "Possible match · 1 item to confirm",
  },
  {
    id: "mci",
    screener: "Memory clinic coordinator",
    condition: "Mild cognitive impairment, suspected early Alzheimer’s",
    trial: "Phase 3 · anti-amyloid antibody in early Alzheimer’s disease",
    note: [
      { mark: "71-year-old", row: 0 },
      " man, 2 years of progressive memory complaints. ",
      "MoCA 22. ",
      { mark: "Referred for further workup", row: 1 },
      ". ",
      { mark: "On apixaban for atrial fibrillation", row: 2 },
      ".",
    ],
    criteria: [
      {
        code: "I1",
        kind: "inclusion",
        text: "Age 60 to 85 years",
        verdict: "met",
        evidence: "“71-year-old man”",
        outcome: "Meets",
      },
      {
        code: "I2",
        kind: "inclusion",
        text: "Amyloid positivity on PET or CSF",
        verdict: "unknown",
        evidence: "“Referred for further workup”, no amyloid result",
        outcome: "Request amyloid PET or CSF",
      },
      {
        code: "E1",
        kind: "exclusion",
        text: "Current anticoagulant therapy",
        verdict: "met",
        evidence: "“On apixaban for atrial fibrillation”",
        outcome: "Excludes",
      },
    ],
    result: "Not eligible · excluded by E1",
  },
];
