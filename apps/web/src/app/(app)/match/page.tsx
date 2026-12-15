import type { Metadata } from "next";
import { Suspense } from "react";

import { MatchForm } from "~/app/_components/match/MatchForm";
import { MarginNote } from "~/app/_components/ui/MarginNote";
import { PageHeader } from "~/app/_components/ui/PageHeader";
import { requireUser } from "~/server/auth";

export const metadata: Metadata = { title: "Find trials · TrialMatch" };

const STEPS = [
  {
    title: "Search recruiting trials",
    detail: "The closest to the note, within the patient’s age and sex",
  },
  { title: "Check every criterion", detail: "Met, not met or unknown, quoted" },
  { title: "Rank the shortlist", detail: "About 10 trials, best fit first" },
];

/** The matcher: paste a note, get a ranked shortlist. */
export default function MatchPage() {
  return (
    <main className="flex flex-1 flex-col">
      <PageHeader
        form="TM-01"
        title="Find trials for a patient"
        lead="Paste the patient's note. TrialMatch ranks recruiting trials and checks every eligibility criterion against it."
      />
      <div className="grid flex-1 grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1fr)_20rem] lg:grid-rows-[1fr_auto]">
        <Suspense fallback={<MatchSkeleton />}>
          <Matcher />
        </Suspense>
        <aside className="flex flex-col gap-6 border-t border-rule bg-field px-4 py-8 sm:px-6 lg:col-start-2 lg:row-start-1 lg:border-t-0">
          <div>
            <span className="field-label text-ink">What happens next</span>
            <ol className="mt-3 border-t border-rule">
              {STEPS.map((step, i) => (
                <li
                  key={step.title}
                  className="grid grid-cols-[1.75rem_1fr] border-b border-rule py-3"
                >
                  <span className="font-display font-bold text-pen [font-stretch:85%]">
                    {i + 1}
                  </span>
                  <span>
                    <span className="block font-semibold">{step.title}</span>
                    <span className="copy-body block">{step.detail}</span>
                  </span>
                </li>
              ))}
            </ol>
          </div>
          <MarginNote>
            The more the note says, the fewer criteria come back Unknown.
          </MarginNote>
        </aside>
      </div>
    </main>
  );
}

async function Matcher() {
  await requireUser("/match");
  return <MatchForm />;
}

function MatchSkeleton() {
  return (
    <div
      aria-hidden="true"
      className="animate-pulse px-4 py-8 sm:px-6 sm:py-10 lg:border-r lg:border-rule"
    >
      <div className="h-2.5 w-48 bg-rule" />
      <div className="mt-5 h-84 border border-rule bg-field" />
      <div className="mt-4 h-11 w-56 bg-field" />
    </div>
  );
}
