import Link from "next/link";
import { sources } from "~/app/(landing)/_content/sources";

/** Footer: the full disclaimer, footnoted sources and the author's GitHub. */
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
          <Link
            href="/login"
            className="text-pen hover:underline pointer-coarse:inline-flex pointer-coarse:min-h-11 pointer-coarse:items-center"
          >
            Sign in
          </Link>
          <Link
            href="/signup?next=/match"
            className="text-pen hover:underline pointer-coarse:inline-flex pointer-coarse:min-h-11 pointer-coarse:items-center"
          >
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
        <a
          href="https://github.com/mitchellheaney"
          className="mt-6 inline-flex items-center gap-2 font-semibold text-ink hover:text-pen hover:underline pointer-coarse:mt-4 pointer-coarse:min-h-11"
        >
          <svg viewBox="0 0 16 16" aria-hidden="true" className="size-4">
            <path
              fill="currentColor"
              d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"
            />
          </svg>
          github.com/mitchellheaney
        </a>
      </div>
    </footer>
  );
}
