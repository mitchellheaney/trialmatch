import type { ReactNode } from "react";

import { cn } from "~/lib/cn";

/**
 * The title block of an app screen: the title in its own ruled row and an
 * optional one-line lead underneath.
 */
export function PageHeader({
  title,
  lead,
  className,
}: {
  title: ReactNode;
  lead?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("border-b border-rule-strong", className)}>
      <h1 className="display px-4 py-4 text-3xl sm:px-6 sm:py-5 sm:text-4xl lg:text-5xl">
        {title}
      </h1>
      {lead ? (
        <div className="border-t border-rule px-4 py-4 sm:px-6">
          <p className="copy-lead">{lead}</p>
        </div>
      ) : null}
    </div>
  );
}
