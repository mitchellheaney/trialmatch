import type { ComponentProps } from "react";

import { cn } from "~/lib/cn";

/** A printed field label: small caps, as on a case report form. */
export function Label({ className, ...props }: ComponentProps<"label">) {
  return <label className={cn("field-label text-ink", className)} {...props} />;
}
