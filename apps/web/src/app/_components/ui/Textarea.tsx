import type { ComponentProps } from "react";

import { cn } from "~/lib/cn";

/**
 * A ruled writing area: the lines sit under each row of text (28px leading),
 * like the source-note panel on the landing page.
 */
export function Textarea({ className, ...props }: ComponentProps<"textarea">) {
  return (
    <textarea
      className={cn(
        "w-full border border-rule-strong bg-paper px-4 pt-[0.3rem] pb-4 text-base leading-7 text-ink sm:text-[0.9375rem]",
        "bg-[repeating-linear-gradient(to_bottom,transparent_0,transparent_calc(1.75rem-1px),var(--rule)_calc(1.75rem-1px),var(--rule)_1.75rem)] bg-local",
        "transition-[border-color,box-shadow] hover:border-ink-muted",
        "focus-visible:border-pen focus-visible:shadow-[inset_0_-2px_0_var(--pen)] focus-visible:outline-none",
        "disabled:cursor-not-allowed disabled:bg-field disabled:opacity-60",
        className,
      )}
      {...props}
    />
  );
}
