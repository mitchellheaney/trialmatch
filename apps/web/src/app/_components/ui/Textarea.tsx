import type { ComponentProps } from "react";

import { cn } from "~/lib/cn";

export function Textarea({ className, ...props }: ComponentProps<"textarea">) {
  return (
    <textarea
      className={cn(
        "w-full rounded-lg border border-border-strong bg-surface p-4 text-sm",
        "transition-colors placeholder:text-muted",
        "hover:border-muted focus-visible:border-accent",
        "disabled:cursor-not-allowed disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
}
