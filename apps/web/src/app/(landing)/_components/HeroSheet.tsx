import { HeroDemo } from "~/app/(landing)/_components/HeroDemo";
import { IndexFreshness } from "~/app/(landing)/_components/IndexFreshness";
import { MarginNote } from "~/app/_components/ui/MarginNote";
import { Stamp } from "~/app/_components/ui/Stamp";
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
 * Part A. The first viewport: what TrialMatch does, the primary action, and
 * the product doing it on one synthetic note.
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
            Find the trials your patient may qualify for.
          </h1>
          <p className="copy-lead mt-5">
            Paste a patient note. TrialMatch ranks recruiting trials by fit and
            checks every eligibility criterion against the note, quoting the
            line behind each answer.
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-x-6 gap-y-3">
            <Stamp id="hero-cta" href="/signup?next=/match" size="lg">
              Start screening
            </Stamp>
            <a
              href="#example"
              className="text-sm font-semibold text-pen underline hover:text-pen-hover pointer-coarse:inline-flex pointer-coarse:min-h-11 pointer-coarse:items-center"
            >
              Watch an example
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

      <HeroDemo />
    </section>
  );
}
