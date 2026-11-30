import type { ReactNode } from "react";

import { cn } from "~/lib/cn";

/**
 * A fact set as a filled-in form field: a small-caps label cell beside its
 * value. Used wherever copy states a fact (an input, an output, a source)
 * rather than an argument.
 */
export function FieldChip({
  label,
  children,
  tone = "ink",
  className,
}: {
  label: string;
  children: ReactNode;
  tone?: "ink" | "pen" | "unknown";
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex max-w-full items-stretch border text-sm",
        tone === "pen" && "border-pen",
        tone === "unknown" && "border-unknown",
        tone === "ink" && "border-rule-strong",
        className,
      )}
    >
      <span
        className={cn(
          "field-label flex shrink-0 items-center border-r px-2",
          tone === "pen" && "border-pen bg-pen text-paper",
          tone === "unknown" && "border-unknown bg-unknown text-paper",
          tone === "ink" && "border-rule-strong bg-field",
        )}
      >
        {label}
      </span>
      <span className="bg-paper px-2.5 py-1 font-medium">{children}</span>
    </span>
  );
}
