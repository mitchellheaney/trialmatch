"use client";

import { useSuspenseQuery } from "@tanstack/react-query";

import { ProfileForm } from "~/app/_components/account/ProfileForm";
import { Button } from "~/app/_components/ui/Button";
import { signOut } from "~/app/(app)/auth/actions";
import { useTRPC } from "~/trpc/react";

/** Reads profile.me, prefetched on the server by the account page. */
export function AccountCard() {
  const trpc = useTRPC();
  const { data: profile } = useSuspenseQuery(trpc.profile.me.queryOptions());
  const initial = (profile?.fullName || profile?.email || "?")
    .charAt(0)
    .toUpperCase();

  return (
    <section className="flex flex-col gap-6 rounded-xl border border-border bg-surface p-6 shadow-sm">
      <div className="flex items-center gap-4">
        {profile?.avatarUrl ? (
          // A remote avatar from the identity provider; next/image would need
          // its host allow-listed for little gain at this size.
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={profile.avatarUrl}
            alt=""
            width={48}
            height={48}
            referrerPolicy="no-referrer"
            className="size-12 rounded-full"
          />
        ) : (
          <span
            aria-hidden="true"
            className="flex size-12 items-center justify-center rounded-full bg-surface-muted text-lg font-medium text-muted"
          >
            {initial}
          </span>
        )}
        <div className="flex flex-col">
          <span className="font-medium">
            {profile?.fullName || "No name yet"}
          </span>
          <span className="text-sm text-muted">{profile?.email}</span>
        </div>
      </div>

      <ProfileForm fullName={profile?.fullName ?? ""} />

      <form action={signOut} className="border-t border-border pt-6">
        <Button type="submit" variant="secondary">
          Log out
        </Button>
      </form>
    </section>
  );
}
