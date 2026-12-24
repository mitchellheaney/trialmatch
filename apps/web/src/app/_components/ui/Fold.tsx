import type { ReactNode } from "react";

import { cn } from "~/lib/cn";

/**
 * A secondary, closed-by-default section: a native `<details>` whose summary
 * rests on a light Pen Wash in muted print and deepens to full Pen Wash on
 * hover and while open.
 */
export function Fold({
  summary,
  children,
  className,
}: {
  summary: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <details className={cn("group/fold", className)}>
      <summary className="flex cursor-pointer list-none items-center gap-2.5 bg-pen-soft/45 px-4 py-3 text-sm font-medium text-ink-muted -outline-offset-2 transition-colors duration-150 ease-out select-none group-open/fold:bg-pen-soft group-open/fold:text-ink hover:bg-pen-soft hover:text-ink sm:px-6 [&::-webkit-details-marker]:hidden">
        <svg
          viewBox="0 0 24 24"
          aria-hidden="true"
          className="size-4 shrink-0 text-pen transition-transform duration-150 ease-out group-open/fold:rotate-90"
        >
          <path
            d="M9 5l7 7-7 7"
            fill="none"
            stroke="currentColor"
            strokeWidth={2}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        <span className="min-w-0">{summary}</span>
      </summary>
      {children}
    </details>
  );
}
