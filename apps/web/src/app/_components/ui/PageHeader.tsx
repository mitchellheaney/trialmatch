import type { ReactNode } from "react";

import { cn } from "~/lib/cn";

/**
 * The title block of an app screen, like the header of a printed form: the
 * form number in its own ruled cell, the title beside it, and an optional
 * one-line lead underneath.
 */
export function PageHeader({
  form,
  title,
  lead,
  className,
}: {
  /** Form number, e.g. "TM-02". */
  form: string;
  title: ReactNode;
  lead?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("border-b border-rule-strong", className)}>
      <div className="grid grid-cols-[5.5rem_1fr] sm:grid-cols-[7rem_1fr]">
        <div className="flex flex-col justify-center border-r border-rule-strong bg-ink px-3 py-3 text-paper sm:px-4">
          <span className="field-label text-paper/70">Form</span>
          <span className="font-display text-lg font-bold [font-stretch:85%]">
            {form}
          </span>
        </div>
        <h1 className="display px-4 py-4 text-3xl sm:px-6 sm:py-5 sm:text-4xl lg:text-5xl">
          {title}
        </h1>
      </div>
      {lead ? (
        <div className="border-t border-rule px-4 py-4 sm:px-6">
          <p className="copy-lead">{lead}</p>
        </div>
      ) : null}
    </div>
  );
}
