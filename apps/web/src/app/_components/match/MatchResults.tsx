import { TrialResult } from "~/app/_components/match/TrialResult";
import { PartHeader } from "~/app/_components/ui/PartHeader";
import { trialCountLabel } from "~/lib/trialCount";
import type { RankedTrial } from "~/server/agent";

/** The ranked trials of one saved match run, best first. */
export function MatchResults({ trials }: { trials: RankedTrial[] }) {
  return (
    <section aria-labelledby="results-title" className="min-w-0">
      <PartHeader
        id="results-title"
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
        {trialCountLabel(trials.length)}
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
