"use client";

import { type CSSProperties, useEffect, useState } from "react";

import { MARK_PATHS } from "~/app/_components/ui/VerdictMark";
import { cn } from "~/lib/cn";
import {
  OPENING_LINE,
  expectation,
  formatElapsed,
  lineAt,
  lineSlot,
} from "~/lib/matchProgress";
import type { Verdict } from "~/lib/screening";

/** The marks the pen loops through; globals.css times each one. */
const LOOP: Verdict[] = ["met", "unknown", "not-met"];

/**
 * The wait while a match runs: a pen marking a verdict box over and over, a
 * line about what a run does, and the real time elapsed. Mount it when the
 * run starts; `opening` holds the final line and stops the clock once the run
 * is saved. Hidden from screen readers: MatchForm announces start and finish.
 */
export function MatchProgress({ opening }: { opening: boolean }) {
  const [startedAt] = useState(() => Date.now());
  const [now, setNow] = useState(startedAt);

  useEffect(() => {
    if (opening) return;
    const id = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(id);
  }, [opening]);

  const elapsed = now - startedAt;
  const slot = lineSlot(elapsed);
  // The outgoing line stays mounted under the new one so it can fade out.
  const lines = opening
    ? [
        { key: String(slot), text: lineAt(slot), leaving: true },
        { key: "opening", text: OPENING_LINE, leaving: false },
      ]
    : [
        ...(slot > 0
          ? [{ key: String(slot - 1), text: lineAt(slot - 1), leaving: true }]
          : []),
        { key: String(slot), text: lineAt(slot), leaving: false },
      ];

  return (
    <div aria-hidden="true" className="match-progress">
      <div className="min-h-0 overflow-hidden">
        <div className="mt-4 grid grid-cols-[1.75rem_minmax(0,1fr)] items-start gap-x-3 border border-rule bg-paper px-3 py-3 sm:gap-x-4 sm:px-4">
          <PenMark done={opening} />
          <div className="min-w-0">
            <div className="grid min-h-[3.3em] text-[0.9375rem] leading-[1.65] font-medium text-ink sm:min-h-0">
              {lines.map((line) => (
                <p
                  key={line.key}
                  className={
                    line.leaving
                      ? "progress-line-out [grid-area:1/1]"
                      : "progress-line-in [grid-area:1/1]"
                  }
                >
                  {line.text}
                </p>
              ))}
            </div>
            <p className="copy-fine mt-0.5">
              <span className="font-display font-semibold text-ink [font-stretch:88%]">
                {formatElapsed(elapsed)}
              </span>
              {!opening && (
                <>
                  <span className="mx-1.5">·</span>
                  {expectation(elapsed)}
                </>
              )}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

/**
 * A verdict box the pen keeps marking: tick, ring, cross, each drawn, held and
 * lifted off. With reduced motion the ring stands still and pulses. Once the
 * run is saved, a single tick draws in.
 */
function PenMark({ done }: { done: boolean }) {
  const marks = done ? (["met"] as Verdict[]) : LOOP;
  return (
    <span className="relative block size-7 border border-rule-strong bg-paper">
      <svg
        viewBox="0 0 24 24"
        className={cn(
          "absolute inset-0 size-7 overflow-visible text-pen",
          done ? "pen-done" : "pen-loop",
        )}
      >
        {marks.map((verdict) => (
          <g
            key={verdict}
            data-mark={verdict}
            // A tick overshoots the box like a pen stroke, as in the checklist.
            transform={verdict === "met" ? "translate(2 -4)" : undefined}
          >
            {MARK_PATHS[verdict].map((d, stroke) => (
              <path
                key={d}
                d={d}
                pathLength={1}
                fill="none"
                stroke="currentColor"
                strokeWidth={2.4}
                strokeLinecap="round"
                strokeLinejoin="round"
                style={{ "--stroke": stroke } as CSSProperties}
              />
            ))}
          </g>
        ))}
      </svg>
    </span>
  );
}
