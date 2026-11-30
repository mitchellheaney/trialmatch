import { FieldChip } from "~/app/_components/ui/FieldChip";
import { PartHeader } from "~/app/_components/ui/PartHeader";

const REQUESTS = [
  { request: "Brain MRI", criterion: "untreated brain metastases" },
  { request: "Flow cytometry at relapse", criterion: "CD19-positive disease" },
  { request: "Amyloid PET or CSF", criterion: "amyloid positivity" },
];

/** Part E: the rule that makes the checklist trustworthy. */
export function UnknownSection() {
  return (
    <section aria-labelledby="unknown-title" className="mt-12 sm:mt-16">
      <PartHeader part="E" id="unknown-title">
        Unknown is an answer.
      </PartHeader>
      <div className="grid items-center gap-8 px-4 py-10 sm:px-6 md:grid-cols-[minmax(0,18rem)_1fr] md:gap-12 lg:py-14">
        <svg
          viewBox="0 0 200 200"
          aria-hidden="true"
          className="mx-auto w-40 text-unknown sm:w-56 md:w-full"
        >
          <path
            data-scroll-ink
            pathLength={1}
            d="M104 22c46 1 78 34 76 80-2 45-38 77-82 76-44-2-76-36-75-80 1-41 31-73 71-77"
            fill="none"
            stroke="currentColor"
            strokeWidth={7}
            strokeLinecap="round"
          />
          <text
            x="100"
            y="116"
            textAnchor="middle"
            className="fill-ink font-display text-[2.75rem] font-bold"
          >
            ?
          </text>
        </svg>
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
