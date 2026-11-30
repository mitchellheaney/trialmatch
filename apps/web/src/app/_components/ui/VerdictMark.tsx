import { cn } from "~/lib/cn";

/** A criterion verdict: met, not met, or unknown (no evidence). */
export type Verdict = "met" | "not-met" | "unknown";

/** One ballpoint stroke per path; `pathLength={1}` lets CSS draw it in. */
const PATHS: Record<Verdict, string[]> = {
  met: ["M4.5 12.8c1.6 1.2 3 2.7 4.2 4.6C11.3 11.6 15 7.3 20 4"],
  "not-met": [
    "M5.5 5.5c4.2 4.1 8.4 8.6 13 13.2",
    "M18.8 5c-4.5 4.4-8.8 9-13.3 13.6",
  ],
  unknown: [
    "M13.4 4.3c4.1.3 7 3.6 6.6 7.8-.4 4.1-3.9 7-7.9 6.7-4-.3-6.9-3.8-6.5-7.8.4-3.4 3-6.2 6.4-6.6",
  ],
};

/**
 * The screener's mark: a tick (met), a cross (not met) or an open ring
 * (unknown). Shape carries the verdict, so it reads without colour.
 */
export function VerdictMark({
  verdict,
  animate = true,
  className,
}: {
  verdict: Verdict;
  /** False for static marks (column heads) that should not draw in. */
  animate?: boolean;
  className?: string;
}) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className={cn("size-5 overflow-visible text-pen", className)}
    >
      {PATHS[verdict].map((d, i) => (
        <path
          key={d}
          data-ink={animate ? "" : undefined}
          pathLength={1}
          d={d}
          fill="none"
          stroke="currentColor"
          strokeWidth={2.4}
          strokeLinecap="round"
          strokeLinejoin="round"
          style={
            i > 0
              ? {
                  animationDelay:
                    "calc(var(--start, 500ms) + var(--row, 0) * var(--step, 900ms) + 420ms)",
                }
              : undefined
          }
        />
      ))}
    </svg>
  );
}
