import { Checklist } from "~/app/_components/ui/Checklist";
import { FieldChip } from "~/app/_components/ui/FieldChip";
import { Fold } from "~/app/_components/ui/Fold";
import { VerdictBadge } from "~/app/_components/ui/VerdictBadge";
import {
  type CriterionKind,
  type Effect,
  effectOf,
  type TrialVerdict,
  type Verdict,
} from "~/lib/screening";
import { cn } from "~/lib/cn";
import type { RankedTrial } from "~/server/agent";

// What sits under a trial's header: under both columns on phones, under the
// header alone from sm up.
const belowHeader =
  "col-span-2 min-w-0 border-t border-rule sm:col-span-1 sm:col-start-2";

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
 * One ranked trial as a ruled row: its rank in a cell that runs the row's
 * full height, then its verdict, study link and score, and its criteria in a
 * closed fold beneath, inside the rank's column so they read as the trial's.
 */
export function TrialResult({
  trial: { nctId, title, score, criteria },
  rank,
  verdict,
}: {
  trial: RankedTrial;
  rank: number;
  verdict: TrialVerdict;
}) {
  return (
    <li className="grid grid-cols-[3.5rem_minmax(0,1fr)] border-b border-rule-strong sm:grid-cols-[4.5rem_minmax(0,1fr)]">
      <span className="flex justify-center border-r border-rule py-4 font-display text-2xl font-bold text-pen [font-stretch:80%] sm:row-span-2">
        <span className="sr-only">Rank </span>
        {rank}
      </span>
      <div className="min-w-0 px-4 py-4 sm:px-6">
        <h3 className="font-display text-xl leading-snug font-bold text-pretty wrap-break-word [font-stretch:85%]">
          {title}
        </h3>
        <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2">
          <VerdictBadge verdict={verdict} />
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
      {criteria.length > 0 ? (
        // Full width on phones, so the checklist's criterion column has room.
        <Fold summary={summaryOf(criteria)} className={belowHeader}>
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
        </Fold>
      ) : (
        <div className={cn(belowHeader, "px-4 py-3 sm:px-6")}>
          <p className="copy-body">
            This trial lists no eligibility criteria. Check its study page.
          </p>
        </div>
      )}
    </li>
  );
}
