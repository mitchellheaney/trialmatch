"use client";

import type { User } from "@supabase/supabase-js";
import Link from "next/link";
import { useEffect, useState } from "react";

import { Stamp } from "~/app/_components/ui/Stamp";
import { cn } from "~/lib/cn";
import { createClient } from "~/lib/supabase/client";

const cell =
  "flex items-center border-l border-rule px-2.5 text-sm font-medium whitespace-nowrap transition-colors hover:bg-field hover:text-pen sm:px-5";

type Session =
  | { status: "unknown" }
  | { status: "guest" }
  | { status: "signedIn"; user: User };

function initialOf(user: User) {
  const meta = user.user_metadata as { full_name?: string; name?: string };
  return (meta.full_name || meta.name || user.email || "?")
    .trim()
    .charAt(0)
    .toUpperCase();
}

/**
 * The landing header's account cells. The page is static, so the session is
 * read in the browser, for display only: every app page re-checks it on the
 * server. Until it is known the guest cells hold the space, invisible.
 */
export function AccountCells() {
  const [session, setSession] = useState<Session>({ status: "unknown" });
  const [signingOut, setSigningOut] = useState(false);

  useEffect(() => {
    // INITIAL_SESSION fires from the stored session, without a network call.
    const { data } = createClient().auth.onAuthStateChange((_event, s) => {
      setSession(
        s ? { status: "signedIn", user: s.user } : { status: "guest" },
      );
    });
    return () => data.subscription.unsubscribe();
  }, []);

  async function logOut() {
    setSigningOut(true);
    // On success SIGNED_OUT flips the cells back to guest.
    await createClient().auth.signOut();
    setSigningOut(false);
  }

  if (session.status === "signedIn") {
    const email = session.user.email ?? "";
    return (
      <div className="flex">
        <Link
          href="/account"
          aria-label={email ? `Account, ${email}` : "Account"}
          title={email || undefined}
          className="group flex items-center border-l border-rule px-3 sm:px-4"
        >
          <span
            aria-hidden="true"
            className="flex size-8 items-center justify-center border border-rule-strong bg-pen-soft font-display text-base font-bold text-pen [font-stretch:85%] transition-colors group-hover:border-pen group-hover:bg-pen group-hover:text-paper"
          >
            {initialOf(session.user)}
          </span>
        </Link>
        <button
          type="button"
          onClick={logOut}
          disabled={signingOut}
          className={cn(
            cell,
            "cursor-pointer disabled:cursor-wait disabled:text-ink-muted disabled:hover:bg-transparent",
          )}
        >
          Log out
        </button>
      </div>
    );
  }

  return (
    <div className={cn("flex", session.status === "unknown" && "invisible")}>
      <Link href="/login" className={cn(cell, "hidden sm:flex")}>
        Sign in
      </Link>
      <div className="flex items-center border-l border-rule px-3 sm:px-4">
        <Stamp href="/signup?next=/match" variant="outline">
          Sign up
        </Stamp>
      </div>
    </div>
  );
}
