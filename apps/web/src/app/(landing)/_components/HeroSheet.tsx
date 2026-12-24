import { CheckRun, ReplayButton } from "~/app/(landing)/_components/CheckRun";
import { Checklist } from "~/app/_components/ui/Checklist";
import { MarginNote } from "~/app/_components/ui/MarginNote";
import { IndexFreshness } from "~/app/(landing)/_components/IndexFreshness";
import { SourceNote } from "~/app/(landing)/_components/SourceNote";
import { Stamp } from "~/app/_components/ui/Stamp";
import { heroCase } from "~/app/(landing)/_content/cases";
import { indexRefreshedAt } from "~/server/agent";

const HEADER_FIELDS = [
  {
    label: "Trials on file",
    value: "65,000+ recruiting, ClinicalTrials.gov",
    source: 1,
  },
  { label: "Checked", value: "Every inclusion and exclusion criterion" },
  { label: "Guesses", value: "None. No evidence means Unknown." },
] as const;

/**
 * Part A. The first viewport: headline, the one-line offer and the primary
 * action, then the sheet filling itself in against a synthetic note.
 */
export async function HeroSheet() {
  const refreshedAt = await indexRefreshedAt();

  return (
    <section aria-labelledby="hero-title">
      <div className="grid border-b border-rule-strong lg:grid-cols-12">
        <div className="px-4 pt-5 pb-7 sm:px-6 sm:pt-6 lg:col-span-8 lg:border-r lg:border-rule lg:pt-8 lg:pb-9">
          <h1
            id="hero-title"
            className="display text-[2.75rem] sm:text-6xl xl:text-[5.25rem]"
          >
            Every criterion checked. Every answer shown.
          </h1>
          <p className="copy-lead mt-5">
            Paste a patient note. Get ranked trials, with every eligibility
            criterion checked against it.
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-x-6 gap-y-3">
            <Stamp id="hero-cta" href="/signup?next=/match" size="lg">
              Start screening
            </Stamp>
            <a
              href="#case-files"
              className="text-sm font-semibold text-pen underline hover:text-pen-hover pointer-coarse:inline-flex pointer-coarse:min-h-11 pointer-coarse:items-center"
            >
              See four example screenings
            </a>
          </div>
        </div>
        <div className="hidden flex-col border-t border-rule sm:flex lg:col-span-4 lg:border-t-0">
          <dl className="grid sm:grid-cols-3 lg:grid-cols-1">
            {HEADER_FIELDS.map((field, i) => (
              <div
                key={field.label}
                className={
                  i === 0
                    ? "border-rule px-4 py-3 sm:px-6 lg:border-b"
                    : "border-rule px-4 py-3 sm:border-l sm:px-6 lg:border-b lg:border-l-0"
                }
              >
                <dt className="field-label">{field.label}</dt>
                <dd className="mt-0.5 font-medium">
                  {field.value}
                  {"source" in field ? (
                    <a
                      href={`#source-${field.source}`}
                      aria-label={`Source ${field.source}`}
                      className="ml-1 align-super text-xs font-semibold text-pen no-underline hover:underline"
                    >
                      [{field.source}]
                    </a>
                  ) : null}
                  {i === 0 && refreshedAt ? (
                    <IndexFreshness refreshedAt={refreshedAt} />
                  ) : null}
                </dd>
              </div>
            ))}
          </dl>
          <MarginNote className="hidden px-6 pt-6 pb-8 lg:flex">
            Every verdict quotes the line of the note it came from, or names
            what is missing.
          </MarginNote>
        </div>
      </div>

      <CheckRun className="grid lg:grid-cols-12">
        <div className="order-2 lg:order-1 lg:col-span-8 lg:border-r lg:border-rule">
          <dl className="grid border-b border-rule sm:grid-cols-[1fr_auto]">
            <div className="px-4 py-3 sm:px-6">
              <dt className="field-label">Trial · example</dt>
              <dd className="mt-0.5 font-medium">{heroCase.trial}</dd>
            </div>
            <div className="border-t border-rule px-4 py-3 sm:border-t-0 sm:border-l sm:px-6">
              <dt className="field-label">Ranked · example</dt>
              <dd className="mt-0.5 font-medium">1 of 12 candidates</dd>
            </div>
          </dl>
          <Checklist
            rows={heroCase.criteria}
            result={heroCase.result}
            action={<ReplayButton />}
          />
        </div>
        <div className="order-1 border-b border-rule lg:order-2 lg:col-span-4 lg:border-b-0">
          <SourceNote caseFile={heroCase} />
        </div>
      </CheckRun>
    </section>
  );
}
