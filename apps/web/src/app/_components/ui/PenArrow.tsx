import { cn } from "~/lib/cn";

const PATHS = {
  right: "M3 12h17M14 6l6 6-6 6",
  left: "M21 12H4M10 6l-6 6 6 6",
} as const;

/** A drawn pen-stroke arrow for links that go somewhere, in currentColor. */
export function PenArrow({
  direction,
  className,
}: {
  direction: keyof typeof PATHS;
  className?: string;
}) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className={cn("size-5 shrink-0", className)}
    >
      <path
        d={PATHS[direction]}
        fill="none"
        stroke="currentColor"
        strokeWidth={1.8}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
