import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { z } from "zod";

import { MatchResults } from "~/app/_components/match/MatchResults";
import { FieldChip } from "~/app/_components/ui/FieldChip";
import { LocalTime } from "~/app/_components/ui/LocalTime";
import { PageHeader } from "~/app/_components/ui/PageHeader";
import { PenArrow } from "~/app/_components/ui/PenArrow";
import { Stamp } from "~/app/_components/ui/Stamp";
import { requireUser } from "~/server/auth";
import { getQueryClient, trpc } from "~/trpc/server";

export const metadata: Metadata = { title: "Saved search · TrialMatch" };

const isRunId = (id: string) => z.uuid().safeParse(id).success;

/** One saved match run: its ranked trials, without the note. */
export default function SavedRunPage({ params }: PageProps<"/history/[id]">) {
  return (
    <main className="flex flex-1 flex-col">
      <div className="flex border-b border-rule">
        <Link
          href="/history"
          className="flex items-center gap-2 border-r border-rule px-4 py-2.5 text-sm font-medium text-pen -outline-offset-2 transition-colors hover:bg-field sm:px-6"
        >
          <PenArrow direction="left" className="size-4" />
          All searches
        </Link>
      </div>
      <Suspense fallback={<SavedRunSkeleton />}>
        <SavedRun params={params} />
      </Suspense>
    </main>
  );
}

async function SavedRun({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!isRunId(id)) notFound();
  await requireUser(`/history/${id}`);

  const run = await getQueryClient().fetchQuery(
    trpc.history.get.queryOptions({ id }),
  );
  if (!run) notFound();

  return (
    <>
      <PageHeader title={run.title} />
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4 px-4 py-4 sm:px-6">
        <div>
          <div className="flex flex-wrap gap-2">
            <FieldChip label="Searched">
              <LocalTime
                dateTime={run.createdAt.toISOString()}
                format={{
                  day: "numeric",
                  month: "short",
                  year: "numeric",
                  hour: "numeric",
                  minute: "2-digit",
                }}
              />
            </FieldChip>
            <FieldChip label="Trials">{run.trials.length}</FieldChip>
          </div>
          <p className="copy-fine mt-3">
            The note itself isn’t saved, only the trials it was matched to.
          </p>
        </div>
        <Stamp href="/match">New search</Stamp>
      </div>
      <MatchResults trials={run.trials} />
    </>
  );
}

function SavedRunSkeleton() {
  return (
    <div aria-hidden="true" className="animate-pulse">
      <div className="border-b border-rule-strong px-4 py-5 sm:px-6">
        <div className="h-9 w-3/4 max-w-xl bg-field sm:h-12" />
      </div>
      <div className="flex gap-2 px-4 py-4 sm:px-6">
        <div className="h-8 w-56 border border-rule bg-field" />
        <div className="h-8 w-24 border border-rule bg-field" />
      </div>
      <div className="h-20 border-y border-rule-strong bg-field" />
    </div>
  );
}
