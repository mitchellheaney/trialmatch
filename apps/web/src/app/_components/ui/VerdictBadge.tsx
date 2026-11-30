import type { ComponentProps } from "react";

import {
  type Verdict as Mark,
  VerdictMark,
} from "~/app/_components/ui/VerdictMark";
import { cn } from "~/lib/cn";

/** The checker's overall verdict for one trial. */
export type Verdict = "eligible" | "excluded" | "unknown";

const styles: Record<Verdict, { box: string; mark: Mark; label: string }> = {
  eligible: {
    box: "border-met bg-met-soft text-met",
    mark: "met",
    label: "Meets",
  },
  excluded: {
    box: "border-notmet bg-notmet-soft text-notmet",
    mark: "not-met",
    label: "Excluded",
  },
  unknown: {
    box: "border-unknown bg-unknown-soft text-unknown",
    mark: "unknown",
    label: "Unknown",
  },
};

export type VerdictBadgeProps = Omit<ComponentProps<"span">, "children"> & {
  verdict: Verdict;
};

/** A verdict stamped with its mark: tick, cross or ring, then the word. */
export function VerdictBadge({
  verdict,
  className,
  ...props
}: VerdictBadgeProps) {
  const style = styles[verdict];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 border px-2 py-0.5 font-display text-xs font-bold tracking-[0.05em] uppercase [font-stretch:88%]",
        style.box,
        className,
      )}
      {...props}
    >
      <VerdictMark
        verdict={style.mark}
        animate={false}
        className="size-3.5 text-current"
      />
      {style.label}
    </span>
  );
}
