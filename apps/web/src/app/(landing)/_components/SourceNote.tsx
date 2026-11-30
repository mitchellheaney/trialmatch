import type { CSSProperties } from "react";

import type { CaseFile } from "~/app/(landing)/_content/cases";

/**
 * The patient note the checklist is filled from. Phrases the checker quotes
 * are highlighted, each one in step with its criterion row.
 */
export function SourceNote({ caseFile }: { caseFile: CaseFile }) {
  return (
    <figure className="flex h-full flex-col">
      <figcaption className="flex items-baseline justify-between gap-3 border-b border-rule px-4 py-2">
        <span className="field-label text-ink">Source document</span>
        <span className="field-label">Example · synthetic patient</span>
      </figcaption>
      <blockquote className="flex-1 bg-[repeating-linear-gradient(to_bottom,transparent_0,transparent_calc(1.75rem-1px),var(--rule)_calc(1.75rem-1px),var(--rule)_1.75rem)] px-4 pt-[0.3rem] pb-4 text-[0.9375rem] leading-7">
        {caseFile.note.map((segment, i) =>
          typeof segment === "string" ? (
            <span key={i}>{segment}</span>
          ) : (
            <mark
              key={i}
              data-mark-source
              style={{ "--row": segment.row } as CSSProperties}
              className="bg-transparent text-ink"
            >
              {segment.mark}
            </mark>
          ),
        )}
      </blockquote>
    </figure>
  );
}
