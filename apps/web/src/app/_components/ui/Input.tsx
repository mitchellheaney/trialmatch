import type { ComponentProps } from "react";

import { cn } from "~/lib/cn";

/** A boxed form field: square, ruled, with a ballpoint-blue focus edge. */
export function Input({ className, ...props }: ComponentProps<"input">) {
  return (
    <input
      className={cn(
        "h-11 w-full border border-rule-strong bg-paper px-3 text-base text-ink sm:text-[0.9375rem]",
        "transition-[border-color,box-shadow] hover:border-ink-muted",
        "focus-visible:border-pen focus-visible:shadow-[inset_0_-2px_0_var(--pen)] focus-visible:outline-none",
        "disabled:cursor-not-allowed disabled:bg-field disabled:opacity-60 aria-invalid:border-notmet",
        className,
      )}
      {...props}
    />
  );
}
