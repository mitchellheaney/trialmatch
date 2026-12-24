import type { ComponentProps } from "react";

import { cn } from "~/lib/cn";
import { type StampSize, type StampVariant, stampClasses } from "~/lib/stamp";

export type ButtonProps = ComponentProps<"button"> & {
  /** solid: the screen's one primary action. outline: everything else. text: a quiet inline action. */
  variant?: StampVariant | "text";
  size?: StampSize;
};

export function Button({
  variant = "solid",
  size = "md",
  type = "button",
  className,
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      className={cn(
        variant === "text"
          ? "field-label inline-flex items-center gap-1.5 px-2 py-1.5 text-pen transition-colors hover:bg-pen-soft disabled:opacity-45 pointer-coarse:min-h-11"
          : stampClasses({ variant, size }),
        className,
      )}
      {...props}
    />
  );
}
