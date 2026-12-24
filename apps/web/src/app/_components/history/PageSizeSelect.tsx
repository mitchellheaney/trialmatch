"use client";

import { useRouter } from "next/navigation";
import { useId } from "react";

import {
  PAGE_SIZES,
  type PageSize,
  pageHref,
  parsePageParams,
} from "~/lib/pagination";

/** The "Per page" choice under the history list; a new size starts again at page 1. */
export function PageSizeSelect({ pageSize }: { pageSize: PageSize }) {
  const router = useRouter();
  const id = useId();

  return (
    <div className="flex items-center gap-2.5">
      <label htmlFor={id} className="text-sm font-medium text-ink">
        Per page
      </label>
      <div className="relative">
        <select
          id={id}
          value={pageSize}
          onChange={(event) =>
            router.push(
              pageHref("/history", {
                page: 1,
                pageSize: parsePageParams({ size: event.target.value })
                  .pageSize,
              }),
            )
          }
          className="h-9 cursor-pointer appearance-none border border-rule-strong bg-paper pr-8 pl-3 text-base text-ink tabular-nums transition-colors hover:border-ink-muted focus-visible:border-pen focus-visible:shadow-[inset_0_-2px_0_var(--pen)] focus-visible:outline-none sm:text-[0.9375rem] pointer-coarse:h-11"
        >
          {PAGE_SIZES.map((size) => (
            <option key={size} value={size}>
              {size}
            </option>
          ))}
        </select>
        <svg
          viewBox="0 0 24 24"
          aria-hidden="true"
          className="pointer-events-none absolute top-1/2 right-2.5 size-4 -translate-y-1/2 text-pen"
        >
          <path
            d="M6 9.5l6 6 6-6"
            fill="none"
            stroke="currentColor"
            strokeWidth={2}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
    </div>
  );
}
