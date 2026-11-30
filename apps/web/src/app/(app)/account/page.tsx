import type { Metadata } from "next";
import { Suspense } from "react";

import { AccountCard } from "~/app/_components/account/AccountCard";
import { requireUser } from "~/server/auth";
import { HydrateClient, prefetch, trpc } from "~/trpc/server";

export const metadata: Metadata = { title: "Account · TrialMatch" };

export default function AccountPage() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-8 px-6 py-16">
      <h1 className="text-3xl font-semibold tracking-tight">Account</h1>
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
    <div
      aria-hidden="true"
      className="h-64 animate-pulse rounded-xl border border-border bg-surface"
    />
  );
}
