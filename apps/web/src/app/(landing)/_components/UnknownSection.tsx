import { FieldChip } from "~/app/_components/ui/FieldChip";
import { PartHeader } from "~/app/_components/ui/PartHeader";
import { VerdictMark } from "~/app/_components/ui/VerdictMark";
import { cn } from "~/lib/cn";
import type { Verdict } from "~/lib/screening";

const VERDICTS: { verdict: Verdict; label: string }[] = [
  { verdict: "met", label: "Met" },
  { verdict: "not-met", label: "Not met" },
  { verdict: "unknown", label: "Unknown" },
];

const REQUESTS = [
  { request: "Brain MRI", criterion: "untreated brain metastases" },
  { request: "Flow cytometry at relapse", criterion: "CD19-positive disease" },
  { request: "Amyloid PET or CSF", criterion: "amyloid positivity" },
];

/**
 * Part D: the rule that makes the checklist trustworthy, shown on one
 * criterion the note is silent on, then the requests that would settle it.
 */
export function UnknownSection() {
  return (
    <section aria-labelledby="unknown-title" className="mt-12 sm:mt-16">
      <PartHeader part="D" id="unknown-title">
        Unknown is an answer.
      </PartHeader>
      <div className="grid items-center gap-8 px-4 py-10 sm:px-6 md:grid-cols-[minmax(0,20rem)_1fr] md:gap-12 lg:py-14">
        <figure className="w-full max-w-sm justify-self-center border border-rule-strong bg-paper md:max-w-none">
          <figcaption className="flex items-center justify-between border-b border-rule bg-field px-4 py-2">
            <span className="field-label text-ink">Exclusion E2</span>
            <span className="field-label">Example</span>
          </figcaption>
          <p className="px-4 py-3 font-medium">Untreated brain metastases</p>
          <div className="border-t border-rule px-4 py-3">
            <span className="field-label">In the note</span>
            <p className="copy-body mt-1.5 border border-dashed border-rule-strong px-3 py-2 italic">
              No brain imaging mentioned.
            </p>
          </div>
          <div className="grid grid-cols-3 border-t border-rule text-center">
            {VERDICTS.map(({ verdict, label }) => (
              <div
                key={verdict}
                className={cn(
                  "flex flex-col items-center gap-2 border-rule px-2 py-3 not-last:border-r",
                  verdict === "unknown" && "bg-unknown-soft",
                )}
              >
                <span
                  className={cn(
                    "field-label",
                    verdict === "unknown" && "text-unknown",
                  )}
                >
                  {label}
                </span>
                <span className="flex size-7 items-center justify-center border border-rule-strong bg-paper">
                  {verdict === "unknown" ? (
                    <span data-scroll-mark className="contents">
                      <VerdictMark verdict="unknown" animate={false} />
                    </span>
                  ) : null}
                </span>
              </div>
            ))}
          </div>
        </figure>
        <div>
          <p className="copy-lead">
            No evidence in the note? The verdict is{" "}
            <strong className="font-semibold text-unknown">Unknown</strong>,
            never a guess.
          </p>
          <p className="copy-body mt-3">
            TrialMatch never infers a lab value, a stage or a history that isn’t
            written down. It tells you what to request instead.
          </p>
          <ul className="mt-6 grid gap-2">
            {REQUESTS.map((item) => (
              <li
                key={item.request}
                data-scroll-reveal
                className="flex flex-wrap items-center gap-x-3 gap-y-1"
              >
                <FieldChip label="Request" tone="unknown">
                  {item.request}
                </FieldChip>
                <span className="copy-body">for {item.criterion}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
