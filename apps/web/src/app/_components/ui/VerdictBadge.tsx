import type { ComponentProps } from "react";

import { cn } from "~/lib/cn";

/** The checker's verdict for one eligibility criterion. */
export type Verdict = "eligible" | "excluded" | "unknown";

const verdictStyles: Record<Verdict, string> = {
  eligible: "bg-eligible-soft text-eligible",
  excluded: "bg-excluded-soft text-excluded",
  unknown: "bg-unknown-soft text-unknown",
};

const verdictLabels: Record<Verdict, string> = {
  eligible: "Meets",
  excluded: "Excluded",
  unknown: "Unknown",
};

export type VerdictBadgeProps = Omit<ComponentProps<"span">, "children"> & {
  verdict: Verdict;
};

export function VerdictBadge({
  verdict,
  className,
  ...props
}: VerdictBadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
        verdictStyles[verdict],
        className,
      )}
      {...props}
    >
      {verdictLabels[verdict]}
    </span>
  );
}
