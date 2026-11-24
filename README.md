# TrialMatch

Match a patient note to clinical trials the patient may qualify for, with a
criterion-by-criterion explanation for each match. Every AI stage is scored
against NIST's graded TREC Clinical Trials labels.

> Portfolio demo, not medical advice. Uses only synthetic (Synthea) and TREC
> benchmark patients.

## Status

Phase 0: skeleton. The Next.js web app in `apps/web` is set up; the API,
worker, evals and database are still to come.

## Run locally

```bash
cd apps/web
npm install
npm run dev
```

Then open http://localhost:3000.

## Deploying

The web app deploys to Vercel. In the Vercel project settings, set the
**Root Directory** to `apps/web`.
