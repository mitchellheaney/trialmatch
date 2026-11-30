import type { ComponentProps } from "react";

import { VerdictMark } from "~/app/_components/ui/VerdictMark";
import { cn } from "~/lib/cn";

const tones = {
  error: { box: "border-notmet bg-notmet-soft text-notmet", mark: "not-met" },
  success: { box: "border-met bg-met-soft text-met", mark: "met" },
} as const;

type FormMessageProps = ComponentProps<"p"> & { tone: keyof typeof tones };

/**
 * Inline status for a form, marked like a checklist row (a cross for an
 * error, a tick for success). Errors are announced to screen readers.
 */
export function FormMessage({
  tone,
  className,
  children,
  ...props
}: FormMessageProps) {
  return (
    <p
      role={tone === "error" ? "alert" : "status"}
      className={cn(
        "flex items-start gap-2.5 border px-3 py-2.5 text-sm font-medium",
        tones[tone].box,
        className,
      )}
      {...props}
    >
      <VerdictMark
        verdict={tones[tone].mark}
        animate={false}
        className="mt-px size-4 shrink-0 text-current"
      />
      <span>{children}</span>
    </p>
  );
}
