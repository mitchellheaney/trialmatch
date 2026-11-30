import type { ReactNode } from "react";

import { cn } from "~/lib/cn";

/**
 * An aside written in the margin in ballpoint, with a drawn arrow pointing
 * back at the content it annotates. For "why this matters" copy that should
 * read as commentary, not as the main argument.
 */
export function MarginNote({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <aside
      className={cn("flex max-w-[44ch] items-start gap-2 text-pen", className)}
    >
      <svg
        viewBox="0 0 32 24"
        aria-hidden="true"
        className="mt-1 h-5 w-7 shrink-0"
      >
        <path
          d="M30 4C22 3 12 6 6 15M6 15l-1-7M6 15l7-2"
          fill="none"
          stroke="currentColor"
          strokeWidth={1.8}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <p className="font-display text-[0.9375rem] leading-6 font-medium italic [font-stretch:92%]">
        {children}
      </p>
    </aside>
  );
}
