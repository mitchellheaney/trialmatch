# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary: clinicians and research staff who screen patients for clinical
trials (oncologists, research nurses, nurse navigators, site coordinators).
They have a patient's note in front of them and need to know, fast, which
recruiting trials that patient could plausibly enter and why, without hours of
manual chart review against long eligibility criteria.

Secondary (not the marketing audience): patients and caregivers, who benefit
when their care team finds a trial for them.

## Product Purpose

TrialMatch takes a patient note and returns a ranked list of recruiting
clinical trials the patient may qualify for, with a criterion-by-criterion
eligibility verdict for each one. Success: a screener gets from note to a
short, defensible shortlist in minutes, and can see exactly why each trial is
on it.

The marketing landing page presents TrialMatch as a real product for this
audience. The underlying project is a portfolio piece; the landing page still
carries the required disclaimer (see Capabilities and Constraints).

## Positioning

Every match shows its reasoning. Each inclusion and exclusion criterion gets a
verdict (met, not met, unknown) with the quoted evidence from the note. When
the note has no evidence for a criterion, the verdict is "unknown" and the
product says what to ask for; it never guesses. Ranking quality is measured on
NIST's expert-graded TREC Clinical Trials 2021/2022 benchmarks, not asserted.

## Operating Context

- Input: a pasted free-text patient note (history, diagnoses, labs,
  treatments).
- Trial data: ClinicalTrials.gov (API v2, refreshed daily), recruiting trials.
- Pipeline: hybrid retrieval (BM25 + MedCPT embeddings), cross-encoder rerank,
  then a Claude-based agent that checks each criterion; progress streams to the
  browser live.
- Saved patients can be alerted when new matching trials open (planned).

## Capabilities and Constraints

- Built: sign-up and sign-in (Google, email and password), account page, the
  matching pipeline and its results at `/match`.
- Not built yet: live progress, alerts. The landing page may depict features as
  product demonstrations with synthetic data, labelled as examples.
- Terminology: verdicts are exactly "met", "not met", "unknown". For an
  exclusion criterion, "not met" is good for the patient; copy must make that
  legible (e.g. "doesn't exclude").
- Guardrails: not medical advice; only the trial's study team confirms
  eligibility; only synthetic (Synthea) and TREC benchmark patients, never real
  patient data.
- Disclaimer: on the marketing landing page the disclaimer lives in the footer
  and beside the closing CTA (user decision, 2026-12-24; it was also beside
  the hero CTA before). App screens keep the persistent banner.
- Primary CTA: sign up, then the matcher at `/match`.

## Brand Commitments

- Name: TrialMatch (existing wordmark "Trial" + accent "Match").

## Evidence on Hand

Usable, sourced facts (verified 2026-11-27):
- ClinicalTrials.gov: 613,563 studies, 65,411 recruiting (live API count;
  say "65,000+ recruiting").
- About 7.1% of US cancer patients enrol in treatment trials (JCO 2024).
- 64% of adults with chronic conditions say no provider ever discussed trials
  with them; 71% would likely take part if asked (PAN Foundation poll).
- Median eligibility criteria per trial rose from 31 to 49 (2001-05 to
  2016-20); oncology often exceeds 60 (cited via arXiv 2503.15374; preprint).

Absent, never fabricate: customers, testimonials, logos, user counts, pricing,
accuracy or nDCG numbers (no eval has run yet), compliance claims (HIPAA,
SOC 2), outcome claims ("better health").

## Product Principles

1. Show the reasoning, not a score.
2. Unknown is an answer: never guess, say what is missing.
3. Measured, not claimed: quality claims point to benchmark results.
4. The screener decides; TrialMatch shortlists.
5. Synthetic data only, labelled as such.
