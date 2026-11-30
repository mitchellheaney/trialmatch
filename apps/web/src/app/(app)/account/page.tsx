import type { Metadata } from "next";
import { Suspense } from "react";

import { AccountCard } from "~/app/_components/account/AccountCard";
import { PageHeader } from "~/app/_components/ui/PageHeader";
import { requireUser } from "~/server/auth";
import { HydrateClient, prefetch, trpc } from "~/trpc/server";

export const metadata: Metadata = { title: "Account · TrialMatch" };

export default function AccountPage() {
  return (
    <main className="flex flex-1 flex-col">
      <PageHeader form="TM-04" title="Account" />
      <Suspense fallback={<AccountSkeleton />}>
        <AccountDetails />
      </Suspense>
    </main>
  );
}

async function AccountDetails() {
  await requireUser("/account");
  prefetch(trpc.profile.me.queryOptions());

  return (
    <HydrateClient>
      <AccountCard />
    </HydrateClient>
  );
}

function AccountSkeleton() {
  return (
    <div aria-hidden="true" className="grid animate-pulse sm:grid-cols-2">
      {[0, 1].map((i) => (
        <div key={i} className="border-b border-rule px-4 py-5 sm:px-6">
          <div className="h-2.5 w-16 bg-rule" />
          <div className="mt-3 h-4 w-40 bg-field" />
        </div>
      ))}
    </div>
  );
}
