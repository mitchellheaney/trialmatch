import { FieldChip } from "~/app/_components/ui/FieldChip";
import { PartHeader } from "~/app/_components/ui/PartHeader";

const FINDINGS = [
  {
    code: "F1",
    figure: "65,000+",
    text: "trials are recruiting on ClinicalTrials.gov, each with its own criteria.",
    source: 1,
  },
  {
    code: "F2",
    figure: "7.1%",
    text: "of US cancer patients enrol in a treatment trial.",
    source: 2,
  },
  {
    code: "F3",
    figure: "64%",
    text: "of adults with a chronic condition were never told about a trial. 71% would take part if asked.",
    source: 3,
  },
];

/**
 * Part B: why screening stalls, as a findings table. Each finding is one
 * sentence with its figure set inline, and its source as a field; the
 * closing row draws the conclusion.
 */
export function Findings() {
  return (
    <section aria-labelledby="findings-title">
      <PartHeader part="B" id="findings-title">
        The trial exists. Nobody had time to check.
      </PartHeader>
      <ol>
        {FINDINGS.map((finding) => (
          <li
            key={finding.code}
            data-scroll-reveal
            className="grid grid-cols-[3.5rem_1fr] border-b border-rule sm:grid-cols-[4.5rem_1fr_auto]"
          >
            <span className="flex items-start justify-center border-r border-rule py-5 font-display font-semibold text-ink-muted [font-stretch:85%] sm:row-span-1">
              {finding.code}
            </span>
            <p className="copy-lead max-w-[56ch] px-4 py-4 sm:px-6 sm:py-5">
              <strong className="font-display font-bold text-ink [font-stretch:85%]">
                {finding.figure}
              </strong>{" "}
              {finding.text}
            </p>
            <a
              href={`#source-${finding.source}`}
              className="col-start-2 self-center px-4 pb-4 no-underline sm:col-start-auto sm:px-6 sm:pb-0"
            >
              <FieldChip label="Source">[{finding.source}]</FieldChip>
            </a>
          </li>
        ))}
      </ol>
      <div
        data-scroll-reveal
        className="grid grid-cols-[3.5rem_1fr] border-b border-rule-strong bg-field sm:grid-cols-[4.5rem_1fr]"
      >
        <span className="flex items-start justify-center border-r border-rule py-6 text-pen sm:py-7">
          <svg viewBox="0 0 24 24" aria-hidden="true" className="size-6">
            <path
              d="M6 3.5c-.3 5.6.4 10.1 3.8 11.2 2.4.8 6.1.3 9.7.3M19.5 15l-4-3.8M19.5 15l-4 3.8"
              fill="none"
              stroke="currentColor"
              strokeWidth={2}
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </span>
        <p className="max-w-[46ch] px-4 py-5 font-display text-xl leading-snug font-semibold text-balance text-ink [font-stretch:88%] sm:px-6 sm:py-6 sm:text-2xl">
          One patient means dozens of criteria per trial, across hundreds of
          candidates.{" "}
          <span className="text-pen">
            TrialMatch does the first read and shows its work.
          </span>
        </p>
      </div>
    </section>
  );
}
