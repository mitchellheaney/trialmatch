import type { ReactNode, Ref } from "react";

import { cn } from "~/lib/cn";

/**
 * A form part's header row: the part letter in its own ruled navy cell, the
 * title beside it, as on a printed case report form. Without a letter the
 * cell stays as a plain navy block.
 */
export function PartHeader({
  part,
  id,
  headingRef,
  children,
  aside,
  className,
}: {
  part?: string;
  id?: string;
  /** Pass a ref to move focus to the heading from code. */
  headingRef?: Ref<HTMLHeadingElement>;
  children: ReactNode;
  aside?: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "grid grid-cols-[3.5rem_1fr] border-y border-rule-strong sm:grid-cols-[4.5rem_1fr_auto]",
        className,
      )}
    >
      <span
        aria-hidden="true"
        className="flex items-center justify-center border-r border-rule-strong bg-ink font-display text-2xl font-bold text-paper [font-stretch:80%]"
      >
        {part}
      </span>
      <h2
        id={id}
        ref={headingRef}
        tabIndex={headingRef ? -1 : undefined}
        className="display px-4 py-4 text-3xl sm:px-6 sm:text-4xl lg:text-5xl"
      >
        {children}
      </h2>
      {aside ? (
        <div className="col-span-2 border-t border-rule px-4 py-3 sm:col-span-1 sm:flex sm:items-center sm:border-t-0 sm:border-l sm:px-6">
          {aside}
        </div>
      ) : null}
    </div>
  );
}
