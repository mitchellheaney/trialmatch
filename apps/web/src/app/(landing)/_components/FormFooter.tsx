import Link from "next/link";
import { sources } from "~/app/(landing)/_content/sources";

/** Footer: the full disclaimer, footnoted sources and the form's imprint. */
export function FormFooter() {
  return (
    <footer className="grid gap-8 px-4 pt-10 pb-8 text-sm sm:px-6 lg:grid-cols-[1fr_1.4fr]">
      <div>
        <p className="font-display text-lg font-extrabold [font-stretch:85%]">
          Trial<span className="text-pen">Match</span>
        </p>
        <p className="copy-fine mt-3 max-w-[48ch]">
          <span className="field-label mr-1.5 text-ink">Important</span>
          TrialMatch is a demonstration and is not medical advice. It does not
          diagnose or recommend treatment, and only a trial’s study team can
          confirm eligibility. Discuss any trial with the patient’s care team.
          Examples on this page use synthetic patients and illustrative trials.
        </p>
        <nav aria-label="Account" className="mt-4 flex gap-5 font-semibold">
          <Link href="/login" className="text-pen hover:underline">
            Sign in
          </Link>
          <Link href="/signup?next=/match" className="text-pen hover:underline">
            Create an account
          </Link>
        </nav>
      </div>
      <div>
        <h2 className="field-label text-ink">Sources</h2>
        <ol className="mt-3 space-y-2">
          {sources.map((source) => (
            <li
              key={source.id}
              id={`source-${source.id}`}
              className="grid grid-cols-[2rem_1fr] leading-6 text-ink-muted target:text-ink"
            >
              <span className="font-semibold text-pen">[{source.id}]</span>
              <a href={source.href} className="hover:text-pen hover:underline">
                {source.text}
              </a>
            </li>
          ))}
        </ol>
        <p className="field-label mt-6">Form TM-01 · Rev. 2026-11</p>
      </div>
    </footer>
  );
}
