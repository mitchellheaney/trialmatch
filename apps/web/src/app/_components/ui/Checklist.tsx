import type { CSSProperties, ReactNode } from "react";

import { VerdictMark } from "~/app/_components/ui/VerdictMark";
import { cn } from "~/lib/cn";
import {
  type CriterionKind,
  type Effect,
  effectOf,
  type Verdict,
} from "~/lib/screening";

/** One criterion and the checker's answer to it. */
export type ChecklistRow = {
  /** I1 for inclusion, E1 for exclusion, C1 when the section is unknown. */
  code: string;
  kind: CriterionKind;
  text: string;
  verdict: Verdict;
  /** The quoted line of the note behind the verdict, or what is missing. */
  evidence: ReactNode;
  /** Plain-language outcome, e.g. "Doesn't exclude" or "Request brain MRI". */
  outcome: string;
};

const GROUPS: { kind: CriterionKind; label: string }[] = [
  { kind: "inclusion", label: "Inclusion criteria" },
  { kind: "exclusion", label: "Exclusion criteria" },
  { kind: "unknown", label: "Not labelled inclusion or exclusion" },
];

const COLUMNS: Verdict[] = ["met", "not-met", "unknown"];

const verdictLabel: Record<Verdict, string> = {
  met: "Met",
  "not-met": "Not met",
  unknown: "Unknown",
};

const effectTone: Record<Effect, string> = {
  favours: "text-met",
  "rules-out": "text-notmet",
  open: "text-unknown",
};

const rowGrid =
  "grid grid-cols-[2.5rem_minmax(0,1fr)_repeat(3,2.5rem)] lg:grid-cols-[3rem_minmax(0,1.15fr)_repeat(3,4.5rem)_minmax(0,1fr)]";

/**
 * The eligibility checklist: numbered criteria, one tick per row in the Met,
 * Not met or Unknown column, and the quoted evidence beside it. Static
 * markup; wrapping it in `.run` makes the stylesheet fill it in row by row.
 */
export function Checklist({
  rows,
  result,
  action,
  groupHeading: GroupHeading = "h3",
}: {
  rows: ChecklistRow[];
  /** Closes the list with a result row. */
  result?: string;
  /** Rendered at the end of the result row (e.g. a replay control). */
  action?: ReactNode;
  /** Heading level for "Inclusion criteria" and so on, one below the parent's. */
  groupHeading?: "h3" | "h4";
}) {
  const groups = GROUPS.map(({ kind, label }) => ({
    label,
    rows: rows.filter((row) => row.kind === kind),
  })).filter((group) => group.rows.length > 0);

  let rowIndex = 0;

  return (
    <div className="text-sm" style={{ "--rows": rows.length } as CSSProperties}>
      <div
        aria-hidden="true"
        className={cn(rowGrid, "border-b border-rule-strong bg-field")}
      >
        <span className="field-label px-2 py-2">No.</span>
        <span className="field-label px-2 py-2">Criterion</span>
        {COLUMNS.map((column) => (
          <span
            key={column}
            className="field-label border-l border-rule px-1 py-2 text-center leading-tight"
          >
            <VerdictMark
              verdict={column}
              animate={false}
              className="mx-auto size-3.5 text-ink-muted lg:hidden"
            />
            <span className="hidden lg:inline">{verdictLabel[column]}</span>
          </span>
        ))}
        <span className="field-label hidden border-l border-rule px-3 py-2 lg:block">
          Evidence from note
        </span>
      </div>

      {groups.map((group) => (
        <div key={group.label}>
          <GroupHeading className="field-label border-b border-rule bg-paper px-2 py-1.5 text-ink">
            {group.label}
          </GroupHeading>
          <ol>
            {group.rows.map((criterion) => {
              const row = rowIndex++;
              return (
                <li
                  key={criterion.code}
                  data-scan
                  style={{ "--row": row } as CSSProperties}
                  className={cn(rowGrid, "border-b border-rule")}
                >
                  <span className="relative px-2 py-3 font-display font-semibold text-ink-muted [font-stretch:85%]">
                    <svg
                      data-pointer
                      viewBox="0 0 10 12"
                      aria-hidden="true"
                      className="absolute top-[1.05rem] -left-0.5 hidden h-3 w-2.5 text-pen"
                    >
                      <path d="M1 1l8 5-8 5z" fill="currentColor" />
                    </svg>
                    {criterion.code}
                  </span>
                  <span className="px-2 py-3 font-medium text-pretty wrap-break-word">
                    {criterion.text}
                    <span className="sr-only">
                      . Verdict: {verdictLabel[criterion.verdict]}.
                    </span>
                  </span>
                  {COLUMNS.map((column) => (
                    <span
                      key={column}
                      aria-hidden="true"
                      className="flex items-start justify-center border-l border-rule px-1 py-3"
                    >
                      <span className="relative flex size-5 items-center justify-center border border-rule-strong bg-paper">
                        {criterion.verdict === column ? (
                          // A tick overshoots the box like a pen stroke; a cross or ring sits centred.
                          <span
                            className={
                              column === "met"
                                ? "absolute -top-1 left-0.5"
                                : "flex"
                            }
                          >
                            <VerdictMark verdict={column} />
                          </span>
                        ) : null}
                      </span>
                    </span>
                  ))}
                  <span
                    data-evidence
                    className="col-span-4 col-start-2 px-2 pb-3 wrap-break-word lg:col-span-1 lg:col-start-auto lg:border-l lg:border-rule lg:px-3 lg:py-3"
                  >
                    <span className="block text-ink-muted">
                      {criterion.evidence}
                    </span>
                    <span
                      className={cn(
                        "mt-0.5 block font-display text-xs font-bold tracking-[0.05em] uppercase [font-stretch:88%]",
                        effectTone[effectOf(criterion)],
                      )}
                    >
                      {criterion.outcome}
                    </span>
                  </span>
                </li>
              );
            })}
          </ol>
        </div>
      ))}

      {result ? (
        <div className="flex flex-wrap items-center justify-between gap-2 px-2 py-2.5">
          <p
            data-result
            className="flex flex-wrap items-baseline gap-x-3 gap-y-1"
          >
            <span className="field-label">Result</span>
            <span className="font-display text-base font-bold text-pen [font-stretch:90%]">
              {result}
            </span>
          </p>
          {action}
        </div>
      ) : null}
    </div>
  );
}
