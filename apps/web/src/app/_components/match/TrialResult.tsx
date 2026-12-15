import { Checklist } from "~/app/_components/ui/Checklist";
import { FieldChip } from "~/app/_components/ui/FieldChip";
import { VerdictBadge } from "~/app/_components/ui/VerdictBadge";
import {
  type CriterionKind,
  type Effect,
  effectOf,
  trialVerdict,
  type Verdict,
} from "~/lib/screening";
import type { RouterOutputs } from "~/trpc/react";

type RankedTrial = RouterOutputs["match"]["run"]["trials"][number];

const OUTCOMES: Record<CriterionKind, Record<Verdict, string>> = {
  inclusion: {
    met: "Meets",
    "not-met": "Rules out",
    unknown: "Not in note",
  },
  exclusion: {
    met: "Rules out",
    "not-met": "Doesn’t exclude",
    unknown: "Not in note",
  },
  unknown: {
    met: "Confirm with study team",
    "not-met": "Confirm with study team",
    unknown: "Not in note",
  },
};

function summaryOf(criteria: RankedTrial["criteria"]) {
  const count: Record<Effect, number> = { favours: 0, "rules-out": 0, open: 0 };
  for (const criterion of criteria) count[effectOf(criterion)]++;
  const total =
    criteria.length === 1 ? "1 criterion" : `${criteria.length} criteria`;
  return `${total}: ${count.favours} in favour, ${count["rules-out"]} ruling out, ${count.open} open`;
}

/**
 * One ranked trial as a ruled row: its verdict, study link and score, and its
 * criteria in a fold. Only the top trial starts open, because a trial can
 * have over 100 criteria.
 */
export function TrialResult({
  trial: { nctId, title, score, criteria },
  rank,
}: {
  trial: RankedTrial;
  rank: number;
}) {
  return (
    <li className="border-b border-rule-strong">
      <div className="grid grid-cols-[3.5rem_minmax(0,1fr)] sm:grid-cols-[4.5rem_minmax(0,1fr)]">
        <span className="flex justify-center border-r border-rule py-4 font-display text-2xl font-bold text-pen [font-stretch:80%]">
          <span className="sr-only">Rank </span>
          {rank}
        </span>
        <div className="px-4 py-4 sm:px-6">
          <h3 className="font-display text-xl leading-snug font-bold text-pretty wrap-break-word [font-stretch:85%]">
            {title}
          </h3>
          <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2">
            <VerdictBadge verdict={trialVerdict(criteria)} />
            <FieldChip label="Study">
              <a
                href={`https://clinicaltrials.gov/study/${nctId}`}
                target="_blank"
                rel="noreferrer"
                className="text-pen underline hover:text-pen-hover"
              >
                {nctId}
                <span className="sr-only"> (opens in a new tab)</span>
              </a>
            </FieldChip>
            <FieldChip label="Score">{score.toFixed(2)}</FieldChip>
          </div>
        </div>
      </div>
      {criteria.length > 0 ? (
        <details open={rank === 1} className="border-t border-rule">
          <summary className="cursor-pointer px-4 py-3 text-sm font-medium transition-colors marker:text-pen hover:bg-pen-soft sm:px-6">
            {summaryOf(criteria)}
          </summary>
          <div className="border-t border-rule">
            <Checklist
              groupHeading="h4"
              rows={criteria.map(({ quote, rationale, ...criterion }) => ({
                ...criterion,
                evidence: (
                  <>
                    {quote ? <span className="block">“{quote}”</span> : null}
                    {rationale}
                  </>
                ),
                outcome: OUTCOMES[criterion.kind][criterion.verdict],
              }))}
            />
          </div>
        </details>
      ) : (
        <p className="copy-body border-t border-rule px-4 py-3 sm:px-6">
          This trial lists no eligibility criteria. Check its study page.
        </p>
      )}
    </li>
  );
}
