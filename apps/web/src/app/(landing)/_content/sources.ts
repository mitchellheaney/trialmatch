/** Footnoted sources for every figure on the page. */
export const sources = [
  {
    id: 1,
    text: "ClinicalTrials.gov API v2, count of studies with overall status Recruiting, retrieved 27 Nov 2026.",
    href: "https://clinicaltrials.gov/api/v2/studies?countTotal=true&filter.overallStatus=RECRUITING",
  },
  {
    id: 2,
    text: "Unger et al., participation of US cancer patients in clinical research, Journal of Clinical Oncology, 2024 (reported by The ASCO Post).",
    href: "https://ascopost.com/news/april-2024/one-in-five-people-with-cancer-participate-in-clinical-research-new-study-finds/",
  },
  {
    id: 3,
    text: "PAN Foundation, poll of adults with chronic conditions on clinical trial awareness.",
    href: "https://clinicaltrials.panfoundation.org/reports/poll-high-patient-interest-in-clinical-trials-lack-of-provider-invitation/",
  },
] as const;
