import { CaseFiles } from "~/app/(landing)/_components/CaseFiles";
import { PartHeader } from "~/app/_components/ui/PartHeader";
import { caseFiles } from "~/app/(landing)/_content/cases";

/** Part D: four example screenings, one per folder tab. */
export function CaseFilesSection() {
  return (
    <section
      id="case-files"
      aria-labelledby="cases-title"
      className="mt-12 sm:mt-16"
    >
      <PartHeader
        part="D"
        id="cases-title"
        aside={
          <p className="copy-fine max-w-[34ch]">
            <span className="field-label mr-1.5 text-ink">Examples</span>
            Synthetic patients and illustrative trials. Pick a case file to run
            its check.
          </p>
        }
      >
        Built for the people who screen.
      </PartHeader>
      <CaseFiles cases={caseFiles} />
    </section>
  );
}
