import Link from "next/link";
import type { ComponentProps } from "react";

import { cn } from "~/lib/cn";
import { type StampSize, type StampVariant, stampClasses } from "~/lib/stamp";

type StampProps = ComponentProps<typeof Link> & {
  variant?: StampVariant;
  size?: StampSize;
};

/** A link styled as the product's stamped button (see `stampClasses`). */
export function Stamp({ variant, size, className, ...props }: StampProps) {
  return (
    <Link
      className={cn(stampClasses({ variant, size }), className)}
      {...props}
    />
  );
}
