import { AccountCells } from "~/app/(landing)/_components/AccountCells";

const NAV = [
  { href: "#how-it-works", label: "How it works" },
  { href: "#case-files", label: "Case files" },
  { href: "#method", label: "Method" },
];

/** The sheet's header block: wordmark, navigation cells and account cells. */
export function FormHeader() {
  return (
    <header className="grid grid-cols-[1fr_auto] border-b border-rule-strong lg:grid-cols-[1fr_repeat(3,auto)_auto]">
      <a
        href="#top"
        aria-label="TrialMatch, back to top"
        className="flex items-center px-4 py-3 font-display text-xl font-extrabold tracking-[-0.01em] [font-stretch:85%] sm:px-6"
      >
        Trial<span className="text-pen">Match</span>
      </a>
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
      <AccountCells />
    </header>
  );
}
