import { cn } from "~/lib/cn";

export type StampVariant = "solid" | "outline";
export type StampSize = "sm" | "md" | "lg";

const sizes: Record<StampSize, string> = {
  sm: "h-9 px-3.5 text-[0.6875rem] pointer-coarse:h-11",
  md: "h-11 px-5 text-xs",
  lg: "h-14 px-6 text-sm",
};

/**
 * The product's button look, shared by <Stamp> (links) and <Button>: a
 * rubber-stamped box with a double rule. Solid is the one primary action on
 * a screen; outline is everything else.
 */
export function stampClasses({
  variant = "solid",
  size = "md",
}: {
  variant?: StampVariant;
  size?: StampSize;
} = {}) {
  return cn(
    "inline-flex shrink-0 items-center justify-center gap-2 border-2 font-display font-bold tracking-[0.06em] whitespace-nowrap uppercase [font-stretch:92%]",
    "outline-offset-4 transition-[transform,background-color,border-color] duration-150 ease-out active:translate-y-px",
    "disabled:pointer-events-none disabled:opacity-45 aria-disabled:pointer-events-none aria-disabled:opacity-45",
    sizes[size],
    variant === "solid"
      ? "border-pen bg-pen text-paper shadow-[inset_0_0_0_2px_transparent,inset_0_0_0_3px_var(--paper)] hover:border-pen-hover hover:bg-pen-hover"
      : "border-ink bg-paper text-ink shadow-[inset_0_0_0_2px_var(--paper),inset_0_0_0_3px_var(--ink)] hover:bg-field",
  );
}
