import Link from "next/link";
import type { ReactNode } from "react";

import { PageSizeSelect } from "~/app/_components/history/PageSizeSelect";
import { PenArrow } from "~/app/_components/ui/PenArrow";
import { cn } from "~/lib/cn";
import { type PageSize, pageCount, pageHref } from "~/lib/pagination";

/**
 * The ruled bar under the history list: which runs show out of how many, the
 * page size, and Previous / Next when there is more than one page.
 */
export function HistoryPager({
  total,
  page,
  pageSize,
}: {
  total: number;
  page: number;
  pageSize: PageSize;
}) {
  const pages = pageCount(total, pageSize);
  const from = (page - 1) * pageSize + 1;
  const to = Math.min(page * pageSize, total);
  const href = (n: number) => pageHref("/history", { page: n, pageSize });

  return (
    <nav
      aria-label="Pages"
      className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-b border-rule px-4 py-3 sm:px-6"
    >
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
        <p className="text-sm text-ink-muted tabular-nums">
          <span className="font-medium text-ink">
            {from}&ndash;{to}
          </span>{" "}
          of {total}
        </p>
        <PageSizeSelect pageSize={pageSize} />
      </div>
      {pages > 1 && (
        <div className="flex w-full items-center justify-between gap-2 sm:w-auto sm:justify-end">
          <PageLink href={page > 1 ? href(page - 1) : null} rel="prev">
            <PenArrow direction="left" className="size-4" />
            Previous
          </PageLink>
          <p className="px-2 text-sm text-ink-muted tabular-nums">
            Page <span className="font-medium text-ink">{page}</span> of {pages}
          </p>
          <PageLink href={page < pages ? href(page + 1) : null} rel="next">
            Next
            <PenArrow direction="right" className="size-4" />
          </PageLink>
        </div>
      )}
    </nav>
  );
}

/** A Previous or Next link, or a dimmed label at either end of the list. */
function PageLink({
  href,
  rel,
  children,
}: {
  href: string | null;
  rel: "prev" | "next";
  children: ReactNode;
}) {
  const className =
    "inline-flex h-9 items-center gap-1.5 border pointer-coarse:h-11 border-rule-strong bg-paper px-3 text-sm font-medium";

  if (href === null) {
    return (
      <span
        aria-disabled="true"
        className={cn(className, "border-rule text-ink-muted opacity-60")}
      >
        {children}
      </span>
    );
  }
  return (
    <Link
      href={href}
      rel={rel}
      className={cn(
        className,
        "text-pen transition-colors hover:border-ink-muted hover:bg-pen-soft",
      )}
    >
      {children}
    </Link>
  );
}
