import type { Metadata } from "next";
import { Suspense } from "react";

import { HistoryRow } from "~/app/_components/history/HistoryRow";
import { PageHeader } from "~/app/_components/ui/PageHeader";
import { Stamp } from "~/app/_components/ui/Stamp";
import { requireUser } from "~/server/auth";
import { getQueryClient, trpc } from "~/trpc/server";

export const metadata: Metadata = { title: "History · TrialMatch" };

/** Every match run the user has saved, newest first. */
export default function HistoryPage() {
  return (
    <main className="flex flex-1 flex-col">
      <PageHeader
        title="History"
        lead="Every search you've run, newest first, with the note it ran on and its ranked trials."
      />
      <Suspense fallback={<HistorySkeleton />}>
        <SavedRuns />
      </Suspense>
    </main>
  );
}

async function SavedRuns() {
  await requireUser("/history");
  const runs = await getQueryClient().fetchQuery(
    trpc.history.list.queryOptions(),
  );

  if (runs.length === 0) {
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

  return (
    <ol aria-label="Saved searches">
      {runs.map((run) => (
        <HistoryRow key={run.id} {...run} />
      ))}
    </ol>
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
