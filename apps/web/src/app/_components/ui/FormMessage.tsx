import type { ComponentProps } from "react";

import { cn } from "~/lib/cn";

const tones = {
  error: "bg-excluded-soft text-excluded",
  success: "bg-eligible-soft text-eligible",
} as const;

type FormMessageProps = ComponentProps<"p"> & { tone: keyof typeof tones };

/** Inline status for a form. Errors are announced to screen readers. */
export function FormMessage({ tone, className, ...props }: FormMessageProps) {
  return (
    <p
      role={tone === "error" ? "alert" : "status"}
      className={cn("rounded-lg px-3 py-2 text-sm", tones[tone], className)}
      {...props}
    />
  );
}
