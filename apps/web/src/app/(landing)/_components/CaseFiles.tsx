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
    // Left/right for the folder tabs, up/down for the stacked list on phones.
    const delta =
      event.key === "ArrowRight" || event.key === "ArrowDown"
        ? 1
        : event.key === "ArrowLeft" || event.key === "ArrowUp"
          ? -1
          : 0;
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
        className="grid border-b border-rule-strong sm:flex sm:overflow-x-auto sm:px-6 sm:pt-4"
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
                "flex items-center gap-3 text-left transition-colors",
                // Phones: a ruled list, one full-width row per case file.
                "border-b border-rule px-4 py-3 last:border-b-0",
                // sm and up: folder tabs along the sheet's top edge.
                "sm:relative sm:-mb-px sm:shrink-0 sm:rounded-t-[3px] sm:border sm:border-b-0 sm:px-4 sm:pt-2.5 sm:pb-3",
                selected
                  ? "bg-paper sm:z-10 sm:border-rule-strong"
                  : "bg-field hover:bg-pen-soft sm:-ml-px sm:border-rule",
              )}
            >
              <span
                aria-hidden="true"
                className="grid size-4 shrink-0 place-items-center border border-rule-strong bg-paper sm:hidden"
              >
                {selected && <span className="size-2 bg-pen" />}
              </span>
              <span>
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
