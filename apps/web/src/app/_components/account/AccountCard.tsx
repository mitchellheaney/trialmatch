"use client";

import { useSuspenseQuery } from "@tanstack/react-query";

import { ProfileForm } from "~/app/_components/account/ProfileForm";
import { Button } from "~/app/_components/ui/Button";
import { signOut } from "~/app/(app)/auth/actions";
import { useTRPC } from "~/trpc/react";

/**
 * The account sheet: identity fields as a filled-in form, the editable name
 * below, and sign-out in the footer row. Reads profile.me, prefetched on the
 * server by the account page.
 */
export function AccountCard() {
  const trpc = useTRPC();
  const { data: profile } = useSuspenseQuery(trpc.profile.me.queryOptions());
  const initial = (profile?.fullName || profile?.email || "?")
    .charAt(0)
    .toUpperCase();

  return (
    <div className="flex flex-1 flex-col">
      <dl className="grid grid-cols-[auto_minmax(0,1fr)] border-b border-rule sm:grid-cols-[auto_1fr_1fr]">
        <div className="row-span-2 flex items-center border-r border-rule px-4 py-4 sm:row-span-1 sm:px-6">
          {profile?.avatarUrl ? (
            // A remote avatar from the identity provider; next/image would need
            // its host allow-listed for little gain at this size.
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={profile.avatarUrl}
              alt=""
              width={56}
              height={56}
              referrerPolicy="no-referrer"
              className="size-14 border border-rule-strong"
            />
          ) : (
            <span
              aria-hidden="true"
              className="flex size-14 items-center justify-center border border-rule-strong bg-field font-display text-2xl font-bold text-ink-muted [font-stretch:85%]"
            >
              {initial}
            </span>
          )}
        </div>
        <div className="min-w-0 px-4 py-4 sm:border-r sm:border-rule sm:px-6">
          <dt className="field-label">Name</dt>
          <dd className="mt-0.5 font-medium">
            {profile?.fullName || (
              <span className="text-ink-muted">Not given yet</span>
            )}
          </dd>
        </div>
        <div className="min-w-0 border-t border-rule px-4 py-4 sm:border-t-0 sm:px-6">
          <dt className="field-label">Email</dt>
          <dd className="mt-0.5 font-medium [overflow-wrap:anywhere]">
            {profile?.email}
          </dd>
        </div>
      </dl>

      <section aria-labelledby="profile-title" className="px-4 py-8 sm:px-6">
        <h2
          id="profile-title"
          className="font-display text-xl font-bold [font-stretch:85%]"
        >
          Edit your name
        </h2>
        <p className="copy-body mt-1">
          Shown on your account. Your email comes from how you signed in.
        </p>
        <div className="mt-5 max-w-md">
          <ProfileForm fullName={profile?.fullName ?? ""} />
        </div>
      </section>

      <form
        action={signOut}
        className="mt-auto flex items-center justify-between gap-4 border-t border-rule-strong bg-field px-4 py-4 sm:px-6"
      >
        <span className="copy-fine min-w-0 [overflow-wrap:anywhere]">
          Signed in as {profile?.email}
        </span>
        <Button type="submit" variant="outline" size="sm">
          Log out
        </Button>
      </form>
    </div>
  );
}
