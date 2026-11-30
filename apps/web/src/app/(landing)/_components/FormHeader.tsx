import Link from "next/link";
import { Stamp } from "~/app/_components/ui/Stamp";

const NAV = [
  { href: "#how-it-works", label: "How it works" },
  { href: "#case-files", label: "Case files" },
  { href: "#method", label: "Method" },
];

/** The sheet's header block: wordmark, form number, navigation cells. */
export function FormHeader() {
  return (
    <header className="grid grid-cols-[1fr_auto] border-b border-rule-strong lg:grid-cols-[auto_1fr_repeat(3,auto)_auto_auto]">
      <a
        href="#top"
        aria-label="TrialMatch, back to top"
        className="flex items-center px-4 py-3 font-display text-xl font-extrabold tracking-[-0.01em] [font-stretch:85%] sm:px-6"
      >
        Trial<span className="text-pen">Match</span>
      </a>
      <div className="hidden flex-col justify-center border-l border-rule px-4 lg:flex">
        <span className="field-label">Form TM-01</span>
        <span className="text-sm font-medium">Eligibility pre-screen</span>
      </div>
      <nav aria-label="Sections" className="contents">
        {NAV.map((item) => (
          <a
            key={item.href}
            href={item.href}
            className="hidden items-center border-l border-rule px-5 text-sm font-medium transition-colors hover:bg-field hover:text-pen lg:flex"
          >
            {item.label}
          </a>
        ))}
      </nav>
      <Link
        href="/login"
        className="hidden items-center border-l border-rule px-5 text-sm font-medium transition-colors hover:bg-field hover:text-pen sm:flex"
      >
        Sign in
      </Link>
      <div className="flex items-center border-l border-rule px-3 sm:px-4">
        <Stamp href="/signup?next=/match" variant="outline">
          Sign up
        </Stamp>
      </div>
    </header>
  );
}
