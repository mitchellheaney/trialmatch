"use client";

import { useEffect, useRef } from "react";

import { TrialResult } from "~/app/_components/match/TrialResult";
import { PartHeader } from "~/app/_components/ui/PartHeader";
import type { RouterOutputs } from "~/trpc/react";

function headingFor(count: number) {
  if (count === 0) return "No trials found";
  return count === 1 ? "1 trial ranked" : `${count} trials ranked`;
}

/** The trials of one match run, best first. Takes focus when a run arrives. */
export function MatchResults({
  result: { runId, trials },
}: {
  result: RouterOutputs["match"]["run"];
}) {
  const heading = useRef<HTMLHeadingElement>(null);
  const focusedRun = useRef<string>(null);

  // Next.js keeps a page mounted after you leave it and reruns its effects
  // when you return, so remember which run has already taken focus.
  useEffect(() => {
    if (focusedRun.current === runId) return;
    focusedRun.current = runId;
    heading.current?.focus();
  }, [runId]);

  return (
    <section
      aria-labelledby="results-title"
      className="min-w-0 lg:col-span-2 lg:row-start-2"
    >
      <PartHeader
        part="B"
        id="results-title"
        headingRef={heading}
        aside={
          trials.length > 0 ? (
            <p className="copy-fine max-w-[38ch]">
              <span className="field-label mr-1.5 text-ink">Score</span>
              Share of inclusion criteria met, less a little for each unknown
              and a lot if anything rules the patient out.
            </p>
          ) : null
        }
      >
        {headingFor(trials.length)}
      </PartHeader>
      {trials.length > 0 ? (
        <ol>
          {trials.map((trial, i) => (
            <TrialResult key={trial.nctId} trial={trial} rank={i + 1} />
          ))}
        </ol>
      ) : (
        <div className="px-4 py-8 sm:px-6">
          <p className="copy-lead">
            No recruiting trial on file fits this note.
          </p>
          <p className="copy-body mt-2">
            Check that it states the main diagnosis, age and sex, then run it
            again.
          </p>
        </div>
      )}
    </section>
  );
}
