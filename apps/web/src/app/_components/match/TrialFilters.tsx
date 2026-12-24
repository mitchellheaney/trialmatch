import { type ReactNode, useId } from "react";

import { Button } from "~/app/_components/ui/Button";
import { cn } from "~/lib/cn";
import { TRIAL_VERDICT_LABELS, type TrialVerdict } from "~/lib/screening";
import { parseMinScore, TRIAL_VERDICTS } from "~/lib/trialFilter";

/** The filter as the reader has set it, the minimum score still as typed. */
export type FilterDraft = {
  verdicts: ReadonlySet<TrialVerdict>;
  /** Kept as text so a half-typed "0." survives. */
  minScore: string;
};

const SCORE_STEP = 0.05;

const formatScore = (score: number | null) =>
  score === null ? "" : score.toFixed(2);

/**
 * The control bar over the ranked trials, styled as chrome rather than as a
 * result: a Filter cell in the rank column, the trial verdicts as one joined
 * segmented control, a stepped minimum score, and how many trials show.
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
  const minScore = parseMinScore(draft.minScore);

  function toggle(verdict: TrialVerdict) {
    const verdicts = new Set(draft.verdicts);
    if (!verdicts.delete(verdict)) verdicts.add(verdict);
    onChange({ ...draft, verdicts });
  }

  function setMinScore(score: number | null) {
    onChange({ ...draft, minScore: formatScore(score) });
  }

  // Stepping down from 0 clears the minimum: "Any" also shows the negative
  // scores of excluded trials, which a minimum of 0 hides.
  function stepMinScore(direction: 1 | -1) {
    if (minScore === null) return setMinScore(direction === 1 ? 0 : null);
    if (direction === -1 && minScore === 0) return setMinScore(null);
    const next = Math.round((minScore + direction * SCORE_STEP) * 100) / 100;
    setMinScore(Math.min(1, Math.max(0, next)));
  }

  return (
    <div
      role="group"
      aria-label="Filter trials"
      className="grid border-b-2 border-ink bg-desk sm:grid-cols-[4.5rem_minmax(0,1fr)]"
    >
      <div
        aria-hidden="true"
        className="hidden flex-col items-center justify-center gap-1 border-r border-rule-strong bg-ink py-3 text-paper sm:flex"
      >
        <FunnelIcon className="size-5" />
        <span className="font-display text-[0.6875rem] font-semibold tracking-[0.08em] uppercase [font-stretch:88%]">
          Filter
        </span>
      </div>
      <div className="flex flex-wrap items-center gap-x-5 gap-y-3 px-4 py-3 sm:px-6">
        <div
          role="group"
          aria-label="Verdict"
          className="flex w-full border border-rule-strong bg-paper sm:w-auto"
        >
          {TRIAL_VERDICTS.map((verdict, i) => {
            const on = draft.verdicts.has(verdict);
            return (
              <button
                key={verdict}
                type="button"
                aria-pressed={on}
                onClick={() => toggle(verdict)}
                className={cn(
                  "relative inline-flex h-9 min-w-0 flex-1 cursor-pointer items-center justify-center gap-1 px-1.5 text-sm font-medium transition-colors duration-150 ease-out focus-visible:z-10 sm:flex-none sm:gap-1.5 sm:px-3 pointer-coarse:h-11",
                  i > 0 && "border-l border-rule-strong",
                  on
                    ? "bg-pen text-paper hover:bg-pen-hover"
                    : "text-ink-muted hover:bg-pen-soft hover:text-ink",
                )}
              >
                <CheckIcon
                  className={cn("size-3.5 shrink-0", !on && "invisible")}
                />
                {TRIAL_VERDICT_LABELS[verdict]}
                <span
                  className={cn(
                    "text-xs tabular-nums",
                    on ? "text-pen-soft" : "text-ink-muted",
                  )}
                >
                  {counts[verdict]}
                </span>
              </button>
            );
          })}
        </div>
        <div className="flex items-center gap-2.5">
          <label
            htmlFor={`${id}-score`}
            className="text-sm font-medium text-ink"
          >
            Min score
          </label>
          <div className="flex h-9 border border-rule-strong bg-paper transition-colors focus-within:border-pen hover:border-ink-muted pointer-coarse:h-11">
            <StepButton
              label="Lower min score"
              disabled={minScore === null}
              onClick={() => stepMinScore(-1)}
            >
              <path d="M6 12h12" />
            </StepButton>
            <input
              id={`${id}-score`}
              type="number"
              inputMode="decimal"
              min={0}
              max={1}
              step={SCORE_STEP}
              placeholder="Any"
              value={draft.minScore}
              onChange={(event) =>
                onChange({ ...draft, minScore: event.target.value })
              }
              onBlur={() => setMinScore(minScore)}
              className="w-16 [appearance:textfield] border-x border-rule bg-paper text-center text-base text-ink tabular-nums placeholder:text-ink-muted focus-visible:shadow-[inset_0_-2px_0_var(--pen)] focus-visible:outline-none sm:text-[0.9375rem] [&::-webkit-inner-spin-button]:appearance-none [&::-webkit-outer-spin-button]:appearance-none"
            />
            <StepButton
              label="Raise min score"
              disabled={minScore === 1}
              onClick={() => stepMinScore(1)}
            >
              <path d="M6 12h12M12 6v12" />
            </StepButton>
          </div>
        </div>
        <div className="flex min-h-9 items-center gap-2 sm:ml-auto">
          <p aria-live="polite" className="text-sm text-ink-muted tabular-nums">
            Showing <span className="font-medium text-ink">{shown}</span> of{" "}
            {total}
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

function StepButton({
  label,
  disabled,
  onClick,
  children,
}: {
  label: string;
  disabled: boolean;
  onClick: () => void;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      disabled={disabled}
      onClick={onClick}
      className="relative grid w-9 cursor-pointer place-items-center text-pen transition-colors hover:bg-pen-soft focus-visible:z-10 disabled:cursor-not-allowed disabled:text-rule disabled:hover:bg-transparent pointer-coarse:w-11"
    >
      <svg
        viewBox="0 0 24 24"
        aria-hidden="true"
        className="size-4"
        fill="none"
        stroke="currentColor"
        strokeWidth={2}
        strokeLinecap="round"
      >
        {children}
      </svg>
    </button>
  );
}

function FunnelIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M4 5h16l-6.2 7.4v5.8l-3.6 1.8v-7.6L4 5z" />
    </svg>
  );
}

function CheckIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth={2.6}
      strokeLinecap="square"
    >
      <path d="M5 12.5l4.5 4.5L19 7.5" />
    </svg>
  );
}
