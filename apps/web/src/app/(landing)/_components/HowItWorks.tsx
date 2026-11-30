import { FieldChip } from "~/app/_components/ui/FieldChip";
import { PartHeader } from "~/app/_components/ui/PartHeader";
import { cn } from "~/lib/cn";

const STEPS = [
  {
    title: "Paste the note",
    lead: "Free text, as it is in the chart.",
    facts: [
      { label: "In", value: "History, labs, treatments" },
      { label: "Form filling", value: "None" },
    ],
    aside: null,
  },
  {
    title: "Retrieve and rank",
    lead: "Every recruiting trial is searched, then ordered by fit.",
    facts: [
      { label: "Search", value: "Keyword + semantic" },
      { label: "Order", value: "Clinical reranker" },
    ],
    aside: { label: "Set aside", value: "Trials for a different condition" },
  },
  {
    title: "Check every criterion",
    lead: "Each criterion is checked against the note, with the quote.",
    facts: [
      { label: "Verdicts", value: "Met · Not met · Unknown" },
      { label: "Guesses", value: "None" },
    ],
    aside: { label: "Kept on file", value: "Not eligible, with the reason" },
  },
  {
    title: "Your shortlist",
    lead: "Ranked trials, each with its filled-in checklist.",
    facts: [{ label: "Plus", value: "What to request before referral" }],
    aside: null,
  },
];

/** The vertical rule between two steps, inked in as it scrolls into view. */
function Connector() {
  return (
    <div
      aria-hidden="true"
      className="grid grid-cols-[minmax(0,1fr)_2.5rem_minmax(0,0.8fr)] max-md:grid-cols-1"
    >
      <svg
        viewBox="0 0 10 48"
        preserveAspectRatio="none"
        className="h-12 w-full"
      >
        <path
          data-scroll-ink
          pathLength={1}
          d="M5 0V48"
          stroke="var(--rule-strong)"
          strokeWidth={1.5}
          vectorEffect="non-scaling-stroke"
        />
      </svg>
    </div>
  );
}

/** Part C: the pipeline drawn as a screening flow diagram. */
export function HowItWorks() {
  return (
    <section
      id="how-it-works"
      aria-labelledby="how-title"
      className="mt-12 sm:mt-16"
    >
      <PartHeader part="C" id="how-title">
        From one note to a shortlist you can defend.
      </PartHeader>
      <ol className="px-4 py-8 sm:px-6 sm:py-10">
        {STEPS.map((step, i) => {
          const last = i === STEPS.length - 1;
          return (
            <li key={step.title}>
              <div className="grid items-center md:grid-cols-[minmax(0,1fr)_2.5rem_minmax(0,0.8fr)]">
                <div
                  data-scroll-reveal
                  className={cn(
                    "border bg-paper px-5 py-4",
                    last ? "border-2 border-pen" : "border-rule-strong",
                  )}
                >
                  <h3 className="flex items-baseline gap-3 font-display text-xl font-bold [font-stretch:85%] sm:text-2xl">
                    <span className="text-pen tabular-nums">{i + 1}</span>
                    {step.title}
                  </h3>
                  <p className="copy-lead mt-1.5">{step.lead}</p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {step.facts.map((fact) => (
                      <FieldChip key={fact.label} label={fact.label}>
                        {fact.value}
                      </FieldChip>
                    ))}
                  </div>
                </div>
                {step.aside ? (
                  <>
                    <svg
                      aria-hidden="true"
                      viewBox="0 0 40 10"
                      preserveAspectRatio="none"
                      className="hidden h-3 w-full md:block"
                    >
                      <path
                        data-scroll-ink
                        pathLength={1}
                        d="M0 5H40"
                        stroke="var(--rule-strong)"
                        strokeWidth={1.5}
                        vectorEffect="non-scaling-stroke"
                      />
                    </svg>
                    <div
                      data-scroll-reveal
                      className="mt-3 ml-6 border border-dashed border-rule-strong bg-field px-4 py-3 md:mt-0 md:ml-0"
                    >
                      <span className="field-label block">
                        {step.aside.label}
                      </span>
                      <span className="copy-body mt-0.5 block">
                        {step.aside.value}
                      </span>
                    </div>
                  </>
                ) : null}
              </div>
              {last ? null : <Connector />}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
