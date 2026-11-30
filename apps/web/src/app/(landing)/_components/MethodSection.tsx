import { PartHeader } from "~/app/_components/ui/PartHeader";

const FIELDS = [
  {
    label: "Trial data",
    value: "ClinicalTrials.gov",
    detail: "Recruiting studies only, refreshed daily from the public API.",
    status: null,
  },
  {
    label: "Ranking quality",
    value: "TREC Clinical Trials 2021 & 2022",
    detail: "Measured against NIST’s expert-graded relevance judgements.",
    status: "Pending: no evaluation has run yet",
  },
  {
    label: "Criterion checks",
    value: "Quoted evidence on every verdict",
    detail: "Each verdict shows the line of the note it rests on.",
    status: null,
  },
  {
    label: "Patient data",
    value: "Synthetic patients only",
    detail: "This demonstration never needs real records. Do not paste them.",
    status: null,
  },
];

/**
 * Part F: where the data comes from and how quality is measured. Each field
 * is a label, a short answer, and one line of detail.
 */
export function MethodSection() {
  return (
    <section
      id="method"
      aria-labelledby="method-title"
      className="mt-12 sm:mt-16"
    >
      <PartHeader part="F" id="method-title">
        Measured, not claimed.
      </PartHeader>
      <dl className="grid md:grid-cols-2">
        {FIELDS.map((field, i) => (
          <div
            key={field.label}
            className={
              i % 2 === 0
                ? "border-b border-rule px-4 py-6 sm:px-6 md:border-r"
                : "border-b border-rule px-4 py-6 sm:px-6"
            }
          >
            <dt className="field-label">{field.label}</dt>
            <dd>
              <span className="mt-1.5 block font-display text-xl font-bold [font-stretch:85%]">
                {field.value}
              </span>
              <span className="copy-body mt-1 block">{field.detail}</span>
              {field.status ? (
                <span className="mt-3 inline-flex items-center gap-2 border border-dashed border-unknown px-2.5 py-1 text-xs font-semibold text-unknown">
                  <span
                    aria-hidden="true"
                    className="size-2 rounded-full border-2 border-unknown"
                  />
                  {field.status}
                </span>
              ) : null}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
