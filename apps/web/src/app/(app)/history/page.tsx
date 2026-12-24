import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { HistoryPager } from "~/app/_components/history/HistoryPager";
import { HistoryRow } from "~/app/_components/history/HistoryRow";
import { PageHeader } from "~/app/_components/ui/PageHeader";
import { Stamp } from "~/app/_components/ui/Stamp";
import { pageCount, pageHref, parsePageParams } from "~/lib/pagination";
import { requireUser } from "~/server/auth";
import { getQueryClient, trpc } from "~/trpc/server";

export const metadata: Metadata = { title: "History · TrialMatch" };

type SearchParams = PageProps<"/history">["searchParams"];

/** Every match run the user has saved, newest first, a page at a time. */
export default function HistoryPage({ searchParams }: PageProps<"/history">) {
  return (
    <main className="flex flex-1 flex-col">
      <PageHeader
        title="History"
        lead="Every search you've run, newest first, with the note it ran on and its ranked trials."
      />
      <Suspense fallback={<HistorySkeleton />}>
        <SavedRuns searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function SavedRuns({ searchParams }: { searchParams: SearchParams }) {
  await requireUser("/history");
  const params = parsePageParams(await searchParams);
  const { runs, total, page, pageSize } = await getQueryClient().fetchQuery(
    trpc.history.list.queryOptions(params),
  );

  if (total === 0) {
    return (
      <div className="px-4 py-10 sm:px-6 sm:py-12">
        <h2 className="display text-3xl sm:text-4xl">No searches yet</h2>
        <p className="copy-body mt-3">
          Each match you run is saved here automatically, so you can reopen its
          ranked trials at any time.
        </p>
        <Stamp href="/match" className="mt-6">
          Find trials
        </Stamp>
      </div>
    );
  }

  // Past the end, e.g. after deleting the last run on the last page.
  const lastPage = pageCount(total, pageSize);
  if (page > lastPage)
    redirect(pageHref("/history", { page: lastPage, pageSize }));

  return (
    <>
      <ol aria-label="Saved searches">
        {runs.map((run) => (
          <HistoryRow key={run.id} {...run} />
        ))}
      </ol>
      <HistoryPager total={total} page={page} pageSize={pageSize} />
    </>
  );
}

function HistorySkeleton() {
  return (
    <div aria-hidden="true" className="animate-pulse">
      {[0, 1, 2].map((i) => (
        <div
          key={i}
          className="grid grid-cols-[3.5rem_1fr] border-b border-rule sm:grid-cols-[4.5rem_1fr]"
        >
          <div className="border-r border-rule py-4">
            <div className="mx-auto h-6 w-6 bg-field" />
            <div className="mx-auto mt-1.5 h-2.5 w-7 bg-rule" />
          </div>
          <div className="px-4 py-4 sm:px-6">
            <div className="h-5 w-72 max-w-full bg-field" />
            <div className="mt-2 h-2.5 w-36 bg-rule" />
          </div>
        </div>
      ))}
    </div>
  );
}
