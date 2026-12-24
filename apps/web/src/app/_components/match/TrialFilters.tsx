import { useId } from "react";

import { Button } from "~/app/_components/ui/Button";
import { Input } from "~/app/_components/ui/Input";
import { Label } from "~/app/_components/ui/Label";
import { VerdictMark } from "~/app/_components/ui/VerdictMark";
import { cn } from "~/lib/cn";
import {
  TRIAL_VERDICT_LABELS,
  type TrialVerdict,
  type Verdict,
} from "~/lib/screening";
import { parseMinScore, TRIAL_VERDICTS } from "~/lib/trialFilter";

/** The filter as the reader has set it, the minimum score still as typed. */
export type FilterDraft = {
  verdicts: ReadonlySet<TrialVerdict>;
  /** Kept as text so a half-typed "0." survives. */
  minScore: string;
};

const MARKS: Record<TrialVerdict, { mark: Verdict; tone: string }> = {
  eligible: { mark: "met", tone: "text-met" },
  unknown: { mark: "unknown", tone: "text-unknown" },
  excluded: { mark: "not-met", tone: "text-notmet" },
};

/**
 * The filter strip over the ranked trials: a ticked box per trial verdict
 * with its count, a minimum score, and how many trials are showing.
 */
export function TrialFilters({
  draft,
  onChange,
  counts,
  shown,
  total,
  onReset,
}: {
  draft: FilterDraft;
  onChange: (draft: FilterDraft) => void;
  counts: Record<TrialVerdict, number>;
  shown: number;
  total: number;
  /** Shown only while a filter is set. */
  onReset: (() => void) | null;
}) {
  const id = useId();

  function toggle(verdict: TrialVerdict) {
    const verdicts = new Set(draft.verdicts);
    if (!verdicts.delete(verdict)) verdicts.add(verdict);
    onChange({ ...draft, verdicts });
  }

  function clampMinScore() {
    const minScore = parseMinScore(draft.minScore);
    onChange({ ...draft, minScore: minScore === null ? "" : String(minScore) });
  }

  return (
    <div className="grid grid-cols-[3.5rem_minmax(0,1fr)] border-b border-rule-strong bg-field sm:grid-cols-[4.5rem_minmax(0,1fr)]">
      <span aria-hidden="true" className="border-r border-rule" />
      <div className="flex flex-wrap items-end gap-x-6 gap-y-3 px-4 py-3 sm:px-6">
        <div role="group" aria-labelledby={`${id}-verdict`}>
          <span id={`${id}-verdict`} className="field-label mb-1.5 block">
            Verdict
          </span>
          <div className="flex flex-wrap gap-2">
            {TRIAL_VERDICTS.map((verdict) => {
              const on = draft.verdicts.has(verdict);
              const { mark, tone } = MARKS[verdict];
              return (
                <button
                  key={verdict}
                  type="button"
                  aria-pressed={on}
                  onClick={() => toggle(verdict)}
                  className={cn(
                    "inline-flex h-9 cursor-pointer items-center gap-2 border px-2.5 transition-colors duration-150 ease-out hover:bg-pen-soft",
                    on
                      ? "border-rule-strong bg-paper"
                      : "border-dashed border-rule-strong",
                  )}
                >
                  <span
                    aria-hidden="true"
                    className="relative flex size-4 shrink-0 border border-rule-strong bg-paper"
                  >
                    {on ? (
                      <VerdictMark
                        verdict="met"
                        animate={false}
                        className="absolute -top-1 left-0 size-4"
                      />
                    ) : null}
                  </span>
                  <span
                    className={cn(
                      "inline-flex items-center gap-1 font-display text-xs font-bold tracking-[0.05em] uppercase [font-stretch:88%]",
                      on ? tone : "text-ink-muted",
                    )}
                  >
                    <VerdictMark
                      verdict={mark}
                      animate={false}
                      className="size-3.5 text-current"
                    />
                    {TRIAL_VERDICT_LABELS[verdict]}
                  </span>
                  <span className="text-sm font-medium text-ink-muted">
                    {counts[verdict]}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
        <div>
          <Label htmlFor={`${id}-score`} className="mb-1.5 block">
            Min score
          </Label>
          <Input
            id={`${id}-score`}
            type="number"
            inputMode="decimal"
            min={0}
            max={1}
            step={0.05}
            placeholder="Any"
            value={draft.minScore}
            onChange={(event) =>
              onChange({ ...draft, minScore: event.target.value })
            }
            onBlur={clampMinScore}
            className="h-9 w-24"
          />
        </div>
        <div className="flex min-h-9 items-center gap-2 sm:ml-auto">
          <p aria-live="polite" className="copy-fine">
            Showing {shown} of {total}
          </p>
          {onReset ? (
            <Button variant="text" onClick={onReset}>
              Reset
            </Button>
          ) : null}
        </div>
      </div>
    </div>
  );
}
