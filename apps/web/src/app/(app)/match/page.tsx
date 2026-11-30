import type { Metadata } from "next";

import { Button } from "~/app/_components/ui/Button";
import { Disclaimer } from "~/app/_components/ui/Disclaimer";
import { FieldChip } from "~/app/_components/ui/FieldChip";
import { MarginNote } from "~/app/_components/ui/MarginNote";
import { PageHeader } from "~/app/_components/ui/PageHeader";
import { Textarea } from "~/app/_components/ui/Textarea";

export const metadata: Metadata = { title: "Find trials · TrialMatch" };

const STEPS = [
  {
    title: "Retrieve and rank",
    detail: "Every recruiting trial, ordered by fit",
  },
  { title: "Check every criterion", detail: "Met, not met or unknown, quoted" },
  { title: "Shortlist", detail: "With what to request before referral" },
];

/** The matcher: paste a note, get a ranked shortlist (pipeline not wired yet). */
export default function MatchPage() {
  return (
    <main className="flex flex-1 flex-col">
      <PageHeader
        form="TM-01"
        title="Find trials for a patient"
        lead="Paste the patient's note. TrialMatch ranks recruiting trials and checks every eligibility criterion against it."
      />
      <div className="grid flex-1 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <form className="flex flex-col gap-4 px-4 py-8 sm:px-6 sm:py-10 lg:border-r lg:border-rule">
          <div className="flex items-baseline justify-between gap-3">
            <label htmlFor="patient-note" className="field-label text-ink">
              Source document · patient note
            </label>
            <span className="field-label">Synthetic patients only</span>
          </div>
          <Textarea
            id="patient-note"
            name="patientNote"
            rows={12}
            placeholder="e.g. 58-year-old woman, stage IIIB non-small cell lung cancer, EGFR and ALK negative. Progressed after carboplatin/pemetrexed. No immunotherapy to date."
          />
          <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
            <Button type="submit" disabled aria-describedby="match-status">
              Find matching trials
            </Button>
            <span id="match-status">
              <FieldChip label="Status" tone="unknown">
                Matching is not connected yet
              </FieldChip>
            </span>
          </div>
          <Disclaimer />
        </form>
        <aside className="flex flex-col gap-6 border-t border-rule bg-field px-4 py-8 sm:px-6 lg:border-t-0">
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
