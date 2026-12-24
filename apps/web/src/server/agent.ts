import "server-only";

import { TRPCError } from "@trpc/server";
import { cacheLife } from "next/cache";
import { z } from "zod";

import { env } from "~/env";
import type { CriterionKind, Verdict } from "~/lib/screening";

// The agent gives up with a 504 after 90 s, but a cold container adds time
// before that clock starts. Waiting a little longer lets its answer win.
const TIMEOUT_MS = 110_000;

const CODE_PREFIX: Record<CriterionKind, string> = {
  inclusion: "I",
  exclusion: "E",
  unknown: "C",
};

/**
 * One ranked trial as the agent sends it, parsed into our own shape. The
 * agent lists criteria and verdicts apart; here each criterion gets its
 * verdict, and one without a verdict fails the parse rather than be guessed.
 */
const rankedTrial = z
  .object({
    trial: z.object({
      nct_id: z.string().regex(/^NCT\d{8}$/),
      title: z.string(),
    }),
    score: z.number(),
    criteria: z.array(
      z.object({
        type: z.enum(["inclusion", "exclusion", "unknown"]),
        index: z.int(),
        text: z.string(),
      }),
    ),
    verdicts: z.array(
      z.object({
        criterion_index: z.int(),
        verdict: z
          .enum(["met", "not_met", "unknown"])
          .transform((verdict): Verdict =>
            verdict === "not_met" ? "not-met" : verdict,
          ),
        evidence_quote: z.string().nullable(),
        rationale: z.string(),
      }),
    ),
  })
  .transform(({ trial, score, criteria, verdicts }, ctx) => {
    const verdictOf = new Map(verdicts.map((v) => [v.criterion_index, v]));
    const numbered = { inclusion: 0, exclusion: 0, unknown: 0 };

    const judged = criteria.map(({ type: kind, index, text }) => {
      const found = verdictOf.get(index);
      if (!found) {
        ctx.addIssue({ code: "custom", message: "criterion has no verdict" });
        return z.NEVER;
      }
      return {
        code: `${CODE_PREFIX[kind]}${++numbered[kind]}`,
        kind,
        text,
        verdict: found.verdict,
        quote: found.evidence_quote,
        rationale: found.rationale,
      };
    });

    return { nctId: trial.nct_id, title: trial.title, score, criteria: judged };
  });

const SEX = { FEMALE: "female", MALE: "male", OTHER: "other" } as const;

/** Who the agent read the note as describing, in our own shape. */
const patientFacts = z
  .object({
    age_months: z.int().nonnegative().nullable(),
    sex: z
      .enum(["FEMALE", "MALE", "OTHER"])
      .transform((sex) => SEX[sex])
      .nullable(),
    conditions: z.array(z.string()),
  })
  .transform(({ age_months, sex, conditions }) => ({
    ageMonths: age_months,
    sex,
    conditions,
  }));

const matchResponse = z
  .object({
    run_id: z.uuid(),
    patient: patientFacts,
    trials: z.array(rankedTrial),
  })
  .transform(({ run_id, patient, trials }) => ({
    runId: run_id,
    patient,
    trials,
  }));

/** One match run: the patient as the agent read them, and the trials it ranked, best first. */
export type MatchResult = z.output<typeof matchResponse>;

/** The patient facts a run's title is composed from. */
export type PatientFacts = MatchResult["patient"];

/** One ranked trial, each criterion joined to its verdict. */
export type RankedTrial = MatchResult["trials"][number];

const FAILURES = {
  rejectedNote: {
    code: "BAD_REQUEST",
    message: "The matching service could not use that note.",
  },
  timeout: {
    code: "GATEWAY_TIMEOUT",
    message: "Matching took too long and was stopped. Try again.",
  },
  unavailable: {
    code: "BAD_GATEWAY",
    message: "The matching service is unavailable. Try again in a few minutes.",
  },
} as const;

const FAILURE_BY_STATUS: Partial<Record<number, keyof typeof FAILURES>> = {
  422: "rejectedNote",
  504: "timeout",
};

/**
 * The error to throw for a failed run. `reason` is logged, so it must never
 * hold the note or anything from the response body. The error has no `cause`
 * because the tRPC error formatter sends parts of it to the browser.
 */
function matchFailure(kind: keyof typeof FAILURES, reason: string) {
  console.error(`[agent] POST /match failed: ${reason}`);
  return new TRPCError(FAILURES[kind]);
}

/**
 * Ask the agent to rank trials for a patient note. Not retried, because the
 * agent pays for LLM calls on every run.
 */
export async function runMatch(note: string): Promise<MatchResult> {
  const signal = AbortSignal.timeout(TIMEOUT_MS);

  const response = await fetch(`${env.AGENT_URL.replace(/\/+$/, "")}/match`, {
    method: "POST",
    headers: {
      authorization: `Bearer ${env.AGENT_TOKEN}`,
      "content-type": "application/json",
    },
    body: JSON.stringify({ note }),
    signal,
  }).catch(() => null);

  if (!response) {
    throw signal.aborted
      ? matchFailure("timeout", "no answer in time")
      : matchFailure("unavailable", "network error");
  }
  if (!response.ok) {
    throw matchFailure(
      FAILURE_BY_STATUS[response.status] ?? "unavailable",
      `status ${response.status}`,
    );
  }

  const body: unknown = await response.json().catch(() => null);
  const result = matchResponse.safeParse(body);
  if (!result.success) {
    throw signal.aborted
      ? matchFailure("timeout", "response cut off")
      : matchFailure("unavailable", "unexpected response body");
  }
  return result.data;
}

/**
 * Ask the agent to start its GPU so the user's next match skips the cold
 * start. Best effort: a failure is logged and never thrown.
 */
export async function warmAgent(): Promise<void> {
  const response = await fetch(`${env.AGENT_URL.replace(/\/+$/, "")}/warm`, {
    method: "POST",
    headers: { authorization: `Bearer ${env.AGENT_TOKEN}` },
    signal: AbortSignal.timeout(10_000),
  }).catch(() => null);
  if (!response?.ok) {
    console.error(
      `[agent] POST /warm failed: ${response ? `status ${response.status}` : "network error"}`,
    );
  }
}

const indexStatus = z.object({
  refreshed_at: z.iso.datetime({ offset: true }).nullable(),
});

/**
 * When the daily sync last refreshed the trial index from ClinicalTrials.gov,
 * as an ISO UTC timestamp, or null if the agent cannot say. Cached for an
 * hour so the static landing page never waits on a cold agent per request.
 */
export async function indexRefreshedAt(): Promise<string | null> {
  "use cache";
  cacheLife("hours");

  const response = await fetch(
    `${env.AGENT_URL.replace(/\/+$/, "")}/index-status`,
    {
      headers: { authorization: `Bearer ${env.AGENT_TOKEN}` },
      signal: AbortSignal.timeout(20_000),
    },
  ).catch(() => null);
  if (!response?.ok) {
    console.error(
      `[agent] GET /index-status failed: ${response ? `status ${response.status}` : "network error"}`,
    );
    return null;
  }
  const result = indexStatus.safeParse(await response.json().catch(() => null));
  return result.success ? result.data.refreshed_at : null;
}
