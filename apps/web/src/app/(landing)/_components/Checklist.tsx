import type { CSSProperties, ReactNode } from "react";

import { VerdictMark } from "~/app/_components/ui/VerdictMark";
import {
  type CaseFile,
  type Criterion,
  type Verdict,
  verdictLabel,
} from "~/app/(landing)/_content/cases";
import { cn } from "~/lib/cn";

const COLUMNS: Verdict[] = ["met", "not-met", "unknown"];

const outcomeTone: Record<Verdict, string> = {
  met: "text-met",
  "not-met": "text-met",
  unknown: "text-unknown",
};

/** Exclusions read the other way round: "met" means the patient is excluded. */
function toneFor(criterion: Criterion) {
  if (criterion.kind === "exclusion" && criterion.verdict === "met") {
    return "text-notmet";
  }
  return outcomeTone[criterion.verdict];
}

const rowGrid =
  "grid grid-cols-[2.5rem_minmax(0,1fr)_repeat(3,2.5rem)] lg:grid-cols-[3rem_minmax(0,1.15fr)_repeat(3,3.75rem)_minmax(0,1fr)]";

/**
 * The eligibility checklist: numbered criteria, one tick per row in the Met,
 * Not met or Unknown column, and the quoted evidence beside it. Static
 * markup; wrapping it in `.run` makes the stylesheet fill it in row by row.
 */
export function Checklist({
  caseFile,
  action,
}: {
  caseFile: CaseFile;
  /** Rendered at the end of the result row (e.g. a replay control). */
  action?: ReactNode;
}) {
  const groups = [
    {
      label: "Inclusion criteria",
      rows: caseFile.criteria.filter((c) => c.kind === "inclusion"),
    },
    {
      label: "Exclusion criteria",
      rows: caseFile.criteria.filter((c) => c.kind === "exclusion"),
    },
  ].filter((group) => group.rows.length > 0);

  let rowIndex = 0;

  return (
    <div
      className="text-sm"
      style={{ "--rows": caseFile.criteria.length } as CSSProperties}
    >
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
              className="mx-auto size-3.5 text-ink-muted sm:hidden"
            />
            <span className="hidden sm:inline">{verdictLabel[column]}</span>
          </span>
        ))}
        <span className="field-label hidden border-l border-rule px-3 py-2 lg:block">
          Evidence from note
        </span>
      </div>

      {groups.map((group) => (
        <div key={group.label}>
          <h3 className="field-label border-b border-rule bg-paper px-2 py-1.5 text-ink">
            {group.label}
          </h3>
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
                  <span className="px-2 py-3 font-medium text-pretty">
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
                          <span className="absolute -top-1 left-0.5">
                            <VerdictMark verdict={column} />
                          </span>
                        ) : null}
                      </span>
                    </span>
                  ))}
                  <span
                    data-evidence
                    className="col-span-4 col-start-2 px-2 pb-3 lg:col-span-1 lg:col-start-auto lg:border-l lg:border-rule lg:px-3 lg:py-3"
                  >
                    <span className="block text-ink-muted">
                      {criterion.evidence}
                    </span>
                    <span
                      className={cn(
                        "mt-0.5 block font-display text-xs font-bold tracking-[0.05em] uppercase [font-stretch:88%]",
                        toneFor(criterion),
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

      <div className="flex flex-wrap items-center justify-between gap-2 px-2 py-2.5">
        <p
          data-result
          className="flex flex-wrap items-baseline gap-x-3 gap-y-1"
        >
          <span className="field-label">Result</span>
          <span className="font-display text-base font-bold text-pen [font-stretch:90%]">
            {caseFile.result}
          </span>
        </p>
        {action}
      </div>
    </div>
  );
}
