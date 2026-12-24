import Link from "next/link";
import { Disclaimer } from "~/app/_components/ui/Disclaimer";
import { Stamp } from "~/app/_components/ui/Stamp";

/** The close: the form's signature block, where the screener signs on. */
export function ClosingSignature() {
  return (
    <section
      aria-labelledby="closing-title"
      className="mt-12 border-y-2 border-ink sm:mt-16"
    >
      <div className="grid gap-8 px-4 py-10 sm:px-6 sm:py-14 lg:grid-cols-[1.2fr_1fr] lg:items-end">
        <h2
          id="closing-title"
          className="display max-w-[16ch] text-4xl sm:text-6xl"
        >
          Screen your next patient against every recruiting trial.
        </h2>
        <div>
          <div className="flex flex-wrap items-center gap-4">
            <Stamp href="/signup?next=/match" size="lg">
              Start screening
            </Stamp>
            <Link
              href="/login"
              className="text-sm font-semibold text-pen underline hover:text-pen-hover pointer-coarse:inline-flex pointer-coarse:min-h-11 pointer-coarse:items-center"
            >
              I already have an account
            </Link>
          </div>
          <div className="mt-6 grid grid-cols-[1fr_8rem] gap-4">
            <div>
              <svg
                viewBox="0 0 240 40"
                aria-hidden="true"
                className="h-10 w-full text-pen"
                preserveAspectRatio="xMinYMid meet"
              >
                <path
                  data-scroll-ink
                  pathLength={1}
                  d="M6 30c10-18 18-24 22-16s-6 18 2 14 14-22 20-18-2 16 6 14 12-12 18-10 4 10 12 6 20-10 34-8"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth={2}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <span className="field-label block border-t border-ink pt-1">
                Screener signature
              </span>
            </div>
            <div className="flex flex-col justify-end">
              <span className="font-medium tabular-nums">27 / 11 / 2026</span>
              <span className="field-label block border-t border-ink pt-1">
                Date
              </span>
            </div>
          </div>
          <Disclaimer className="mt-6" />
        </div>
      </div>
    </section>
  );
}
