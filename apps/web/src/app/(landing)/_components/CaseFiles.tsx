"use client";

import {
  type CSSProperties,
  type KeyboardEvent,
  startTransition,
  useRef,
  useState,
  ViewTransition,
} from "react";

import { Checklist } from "~/app/_components/ui/Checklist";
import { SourceNote } from "~/app/(landing)/_components/SourceNote";
import type { CaseFile } from "~/app/(landing)/_content/cases";
import { cn } from "~/lib/cn";

/**
 * Folder tabs, one per example screening. Switching pulls a new sheet from
 * the folder (a view transition) and runs its check from the top.
 */
export function CaseFiles({ cases }: { cases: CaseFile[] }) {
  const [activeId, setActiveId] = useState(cases[0]!.id);
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);
  const active = cases.find((c) => c.id === activeId) ?? cases[0]!;

  function select(id: string) {
    startTransition(() => setActiveId(id));
  }

  function onKeyDown(event: KeyboardEvent, index: number) {
    const delta =
      event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!delta) return;
    event.preventDefault();
    const next = (index + delta + cases.length) % cases.length;
    tabs.current[next]?.focus();
    select(cases[next]!.id);
  }

  return (
    <div>
      <div
        role="tablist"
        aria-label="Example screenings"
        className="flex overflow-x-auto border-b border-rule-strong px-2 pt-4 sm:px-6"
      >
        {cases.map((c, i) => {
          const selected = c.id === activeId;
          return (
            <button
              key={c.id}
              ref={(el) => {
                tabs.current[i] = el;
              }}
              type="button"
              role="tab"
              id={`case-tab-${c.id}`}
              aria-selected={selected}
              aria-controls="case-panel"
              tabIndex={selected ? 0 : -1}
              onClick={() => select(c.id)}
              onKeyDown={(event) => onKeyDown(event, i)}
              className={cn(
                "relative -mb-px shrink-0 rounded-t-[3px] border border-b-0 px-4 pt-2.5 pb-3 text-left transition-colors",
                selected
                  ? "z-10 border-rule-strong bg-paper"
                  : "-ml-px border-rule bg-field hover:bg-pen-soft",
              )}
            >
              <span
                className={cn(
                  "block font-display text-sm font-bold [font-stretch:88%]",
                  selected ? "text-ink" : "text-ink-muted",
                )}
              >
                {c.screener}
              </span>
              <span className="block text-xs text-ink-muted">
                {c.condition}
              </span>
            </button>
          );
        })}
      </div>

      <ViewTransition name="case-sheet">
        <div
          id="case-panel"
          role="tabpanel"
          aria-labelledby={`case-tab-${active.id}`}
          className="grid lg:grid-cols-12"
        >
          <div className="border-b border-rule lg:col-span-8 lg:border-r lg:border-b-0">
            <dl className="grid grid-cols-1 border-b border-rule sm:grid-cols-2">
              <div className="px-4 py-3 sm:border-r sm:border-rule sm:px-6">
                <dt className="field-label">Trial</dt>
                <dd className="mt-0.5 font-medium">{active.trial}</dd>
              </div>
              <div className="border-t border-rule px-4 py-3 sm:border-t-0 sm:px-6">
                <dt className="field-label">Screened by</dt>
                <dd className="mt-0.5 font-medium">{active.screener}</dd>
              </div>
            </dl>
            <div
              key={active.id}
              className="run"
              style={{ "--start": "250ms", "--step": "650ms" } as CSSProperties}
            >
              <Checklist rows={active.criteria} result={active.result} />
            </div>
          </div>
          <div
            key={`${active.id}-note`}
            className="run lg:col-span-4"
            style={{ "--start": "250ms", "--step": "650ms" } as CSSProperties}
          >
            <SourceNote caseFile={active} />
          </div>
        </div>
      </ViewTransition>
    </div>
  );
}
