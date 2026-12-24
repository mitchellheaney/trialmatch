"use client";

import { createContext, type ReactNode, use, useState } from "react";

const ReplayContext = createContext<(() => void) | null>(null);

/**
 * Wraps a checklist and its source note so the stylesheet fills them in on
 * load (`.run`). Replaying gives the wrapper a new key, which remounts the
 * markup and restarts the CSS animations.
 */
export function CheckRun({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  const [run, setRun] = useState(0);

  return (
    <ReplayContext value={() => setRun((n) => n + 1)}>
      <div key={run} className={`run ${className ?? ""}`}>
        {children}
      </div>
    </ReplayContext>
  );
}

/** Restarts the nearest CheckRun. */
export function ReplayButton() {
  const replay = use(ReplayContext);
  if (!replay) return null;

  return (
    <button
      type="button"
      onClick={replay}
      className="field-label inline-flex items-center gap-1.5 px-2 py-1 text-pen transition-colors hover:bg-pen-soft pointer-coarse:min-h-11"
    >
      <svg viewBox="0 0 16 16" aria-hidden="true" className="size-3.5">
        <path
          d="M13 8a5 5 0 1 1-1.6-3.7M13 2.5v2.8h-2.8"
          fill="none"
          stroke="currentColor"
          strokeWidth={1.6}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      Run check again
    </button>
  );
}
