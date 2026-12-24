"use client";

import {
  type CSSProperties,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import { VerdictMark } from "~/app/_components/ui/VerdictMark";
import {
  exampleCriteria,
  exampleNote,
  exampleResult,
  exampleTrial,
} from "~/app/(landing)/_content/example";
import { cn } from "~/lib/cn";
import { type Effect, effectOf } from "~/lib/screening";
import { stampClasses } from "~/lib/stamp";

type Phase = "idle" | "typing" | "sending" | "searching" | "result";

const NOTE_TEXT = exampleNote
  .map((segment) => (typeof segment === "string" ? segment : segment.mark))
  .join("");

const PAUSE_MS = 700;
const CHAR_MS = 17;
const SEND_MS = 550;
const SEARCH_LINES = [
  "Reading the note",
  "Searching every recruiting trial",
  "Checking each criterion of the top 10",
];
const SEARCH_STEP_MS = 600;
const SEARCH_MS = SEARCH_LINES.length * SEARCH_STEP_MS + 400;

// The note's highlights and the result's rows share one clock, so each
// phrase lights up as the criterion it proves is ticked.
const RESULT_CLOCK = {
  "--start": "200ms",
  "--step": "700ms",
  "--rows": exampleCriteria.length,
} as CSSProperties;

const GROUPS = [
  { kind: "inclusion", label: "Must have" },
  { kind: "exclusion", label: "Must not have" },
] as const;

const effectTone: Record<Effect, string> = {
  favours: "text-met",
  "rules-out": "text-notmet",
  open: "text-unknown",
};

const ruledPaper =
  "bg-[repeating-linear-gradient(to_bottom,transparent_0,transparent_calc(1.75rem-1px),var(--rule)_calc(1.75rem-1px),var(--rule)_1.75rem)]";

/**
 * The hero's example: a synthetic note types itself into the form, is sent,
 * and the best-matching trial comes back with each criterion ticked and the
 * phrase that proves it highlighted in the note. It plays once when it
 * scrolls into view. The server, no-JS and reduced-motion render is the
 * finished screening.
 */
export function HeroDemo() {
  const root = useRef<HTMLDivElement>(null);
  const timers = useRef<number[]>([]);
  const frame = useRef(0);
  const [phase, setPhase] = useState<Phase>("result");
  const [typed, setTyped] = useState(NOTE_TEXT.length);
  // Until the client takes over, the stylesheet hides the finished render
  // so it does not flash before the demo rewinds.
  const [pending, setPending] = useState(true);
  const [played, setPlayed] = useState(false);

  const cancel = useCallback(() => {
    timers.current.forEach(clearTimeout);
    timers.current = [];
    cancelAnimationFrame(frame.current);
  }, []);

  const rewind = useCallback(() => {
    cancel();
    setPending(false);
    setPhase("idle");
    setTyped(0);
  }, [cancel]);

  const play = useCallback(() => {
    rewind();
    setPlayed(true);
    const after = (ms: number, step: () => void) => {
      timers.current.push(window.setTimeout(step, ms));
    };
    after(PAUSE_MS, () => {
      setPhase("typing");
      const started = performance.now();
      const type = (now: number) => {
        const count = Math.min(
          NOTE_TEXT.length,
          Math.floor((now - started) / CHAR_MS),
        );
        setTyped(count);
        if (count < NOTE_TEXT.length) {
          frame.current = requestAnimationFrame(type);
          return;
        }
        setPhase("sending");
        after(SEND_MS, () => {
          setPhase("searching");
          after(SEARCH_MS, () => setPhase("result"));
        });
      };
      frame.current = requestAnimationFrame(type);
    });
  }, [rewind]);

  useEffect(() => {
    const node = root.current;
    if (!node) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          observer.disconnect();
          play();
        } else {
          rewind();
        }
      },
      { threshold: 0.35 },
    );
    observer.observe(node);
    return () => {
      observer.disconnect();
      cancel();
    };
  }, [cancel, play, rewind]);

  const pressed = phase === "sending" || phase === "searching";

  return (
    <figure
      ref={root}
      id="example"
      className={cn("scroll-mt-4", pending && "demo-pending")}
    >
      <figcaption className="sr-only">
        Example screening of a synthetic patient. The note reads: {NOTE_TEXT}{" "}
        The best match is {exampleTrial}.{" "}
        {exampleCriteria
          .map((c) => `${c.text}: ${c.outcome}, ${c.evidence}.`)
          .join(" ")}{" "}
        {exampleResult}.
      </figcaption>

      <div aria-hidden="true" className="grid lg:grid-cols-12">
        <div className="flex flex-col border-b border-rule lg:col-span-5 lg:border-r lg:border-b-0">
          <div className="flex items-baseline justify-between gap-3 border-b border-rule px-4 py-2 sm:px-6">
            <span className="field-label text-ink">Patient note</span>
            <span className="field-label">Synthetic patient</span>
          </div>
          <div
            data-demo-content
            style={RESULT_CLOCK}
            className={cn(
              "demo-note flex-1 px-4 pt-[0.3rem] pb-4 text-[0.9375rem] leading-7 sm:px-6",
              ruledPaper,
              phase === "result" && "run",
            )}
          >
            <p className="grid">
              <span className="invisible [grid-area:1/1]">{NOTE_TEXT}</span>
              <span className="[grid-area:1/1]">
                {typed === 0 ? (
                  <span className="text-ink-muted">
                    <Caret />
                    Paste a patient note
                  </span>
                ) : (
                  <>
                    <TypedNote typed={typed} />
                    {phase === "typing" ? <Caret /> : null}
                  </>
                )}
              </span>
            </p>
          </div>
          <div className="border-t border-rule px-4 py-3 sm:px-6">
            <span
              className={cn(
                stampClasses({ variant: pressed ? "solid" : "outline" }),
                "pointer-events-none select-none",
                pressed && "translate-y-px",
              )}
            >
              Find matching trials
            </span>
          </div>
        </div>

        <div className="flex flex-col lg:col-span-7">
          <div className="flex items-baseline justify-between gap-3 border-b border-rule px-4 py-2 sm:px-6">
            <span className="field-label text-ink">Best match</span>
            <span className="field-label">Ranked 1 of 10</span>
          </div>
          <div data-demo-content className="grid flex-1">
            <p
              className={cn(
                "copy-body self-center px-4 py-6 text-center text-ink-muted [grid-area:1/1] sm:px-6",
                phase !== "idle" && phase !== "typing" && phase !== "sending"
                  ? "invisible"
                  : null,
              )}
            >
              The trials that fit appear here.
            </p>

            <ol
              style={
                {
                  "--start": "0ms",
                  "--step": `${SEARCH_STEP_MS}ms`,
                } as CSSProperties
              }
              className={cn(
                "grid content-start gap-3 px-4 py-5 [grid-area:1/1] sm:px-6",
                phase === "searching" ? "run" : "invisible",
              )}
            >
              {SEARCH_LINES.map((line, i) => (
                <li
                  key={line}
                  style={{ "--row": i } as CSSProperties}
                  className="flex items-center gap-3"
                >
                  <MarkBox verdict="met" />
                  <span data-evidence className="font-medium">
                    {line}
                  </span>
                </li>
              ))}
            </ol>

            <div
              style={RESULT_CLOCK}
              className={cn(
                "flex flex-col [grid-area:1/1]",
                phase === "result" ? "run" : "invisible",
              )}
            >
              <div className="grid grid-cols-[3rem_minmax(0,1fr)] border-b border-rule sm:grid-cols-[3.5rem_minmax(0,1fr)]">
                <span className="flex justify-center border-r border-rule py-3 font-display text-2xl font-bold text-pen [font-stretch:80%]">
                  1
                </span>
                <p className="px-4 py-3 font-display text-lg leading-snug font-bold text-pretty [font-stretch:85%] sm:px-5">
                  {exampleTrial}
                </p>
              </div>
              <CriteriaRows />
              <p
                data-result
                className="mt-auto px-4 py-3 font-display text-lg font-bold text-pen [font-stretch:88%] sm:px-6"
              >
                {exampleResult}
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="flex min-h-11 items-center justify-between gap-3 border-t border-rule-strong bg-field px-4 sm:px-6">
        <p className="copy-fine">
          Example, sped up. Synthetic patient, illustrative trial.
        </p>
        {played ? (
          <button
            type="button"
            onClick={play}
            disabled={phase !== "result"}
            className="field-label inline-flex items-center gap-1.5 px-2 py-1 text-pen transition-[background-color,opacity] hover:bg-pen-soft disabled:opacity-0 pointer-coarse:min-h-11"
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
            Play again
          </button>
        ) : null}
      </div>
    </figure>
  );
}

/** The note up to `typed` characters, its quoted phrases as highlights. */
function TypedNote({ typed }: { typed: number }) {
  let left = typed;
  return exampleNote.map((segment, i) => {
    const text = typeof segment === "string" ? segment : segment.mark;
    const shown = text.slice(0, Math.max(0, left));
    left -= text.length;
    if (!shown) return null;
    return typeof segment === "string" ? (
      <span key={i}>{shown}</span>
    ) : (
      <mark
        key={i}
        data-mark-source
        style={{ "--row": segment.row } as CSSProperties}
        className="bg-transparent text-ink"
      >
        {shown}
      </mark>
    );
  });
}

function Caret() {
  return (
    <span className="mr-px inline-block h-[1.1em] w-0.5 translate-y-[0.2em] bg-pen" />
  );
}

/** A form box holding the screener's mark; a tick overshoots it like a pen stroke. */
function MarkBox({ verdict }: { verdict: "met" | "not-met" | "unknown" }) {
  return (
    <span className="relative flex size-6 shrink-0 items-center justify-center border border-rule-strong bg-paper">
      <span className={verdict === "met" ? "absolute -top-1 left-0.5" : "flex"}>
        <VerdictMark verdict={verdict} />
      </span>
    </span>
  );
}

function CriteriaRows() {
  let row = 0;
  return GROUPS.map((group) => (
    <div key={group.kind}>
      <h3 className="field-label border-b border-rule bg-field px-4 py-1.5 text-ink sm:px-6">
        {group.label}
      </h3>
      <ul>
        {exampleCriteria
          .filter((criterion) => criterion.kind === group.kind)
          .map((criterion) => (
            <li
              key={criterion.text}
              style={{ "--row": row++ } as CSSProperties}
              className="grid grid-cols-[1.5rem_minmax(0,1fr)] gap-x-3 border-b border-rule px-4 py-2.5 sm:grid-cols-[1.5rem_minmax(0,1fr)_auto] sm:px-6"
            >
              <span className="pt-0.5">
                <MarkBox verdict={criterion.verdict} />
              </span>
              <span className="min-w-0">
                <span className="block font-medium">{criterion.text}</span>
                <span data-evidence className="block text-sm text-ink-muted">
                  {criterion.evidence}
                </span>
              </span>
              <span
                data-evidence
                className={cn(
                  "col-start-2 mt-1 font-display text-xs font-bold tracking-[0.05em] uppercase [font-stretch:88%] sm:col-start-auto sm:mt-0 sm:self-center sm:text-right",
                  effectTone[effectOf(criterion)],
                )}
              >
                {criterion.outcome}
              </span>
            </li>
          ))}
      </ul>
    </div>
  ));
}
