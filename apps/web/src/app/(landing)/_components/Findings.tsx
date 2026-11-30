import { FieldChip } from "~/app/_components/ui/FieldChip";
import { MarginNote } from "~/app/_components/ui/MarginNote";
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
 * sentence with its figure set inline, and its source as a field.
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
      <MarginNote className="px-4 pt-6 sm:px-6 sm:pl-[calc(4.5rem+1.5rem)]">
        One patient means dozens of criteria per trial, across hundreds of
        candidates. TrialMatch does the first read and shows its work.
      </MarginNote>
    </section>
  );
}
