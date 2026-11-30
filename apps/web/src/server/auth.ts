import "server-only";

import type { User } from "@supabase/supabase-js";
import { redirect } from "next/navigation";
import { connection } from "next/server";

import { safeNext } from "~/lib/safeNext";
import { createClient } from "~/server/supabase/server";

export type CurrentUser = { id: string; email: string | null };

/**
 * The verified signed-in user, or null. getClaims checks the JWT signature,
 * so this is safe to authorise on (unlike getSession).
 */
export async function getCurrentUser(): Promise<CurrentUser | null> {
  // getClaims checks token expiry against the clock, which Next.js forbids
  // during prerendering and runtime prefetches. Mark this as request-time.
  await connection();
  const supabase = await createClient();
  const { data } = await supabase.auth.getClaims();
  const claims = data?.claims;
  if (!claims) return null;
  return { id: claims.sub, email: claims.email ?? null };
}

/** Like getCurrentUser, but sends signed-out users to log in. */
export async function requireUser(next: string): Promise<CurrentUser> {
  const user = await getCurrentUser();
  if (!user) redirect(`/login?next=${encodeURIComponent(next)}`);
  return user;
}

/** Where a brand-new account goes first, to check its name and details. */
export const NEW_ACCOUNT_PATH = "/account";

/**
 * Where to send a user who has just signed in. A new account always starts
 * on the account page; a known user goes to the requested `?next=` if it is
 * safe, otherwise the matcher.
 */
export function postSignInPath(user: User | null, requested: string | null) {
  if (user && isFirstSignIn(user)) return NEW_ACCOUNT_PATH;
  return safeNext(requested);
}

/**
 * Supabase stamps `email_confirmed_at` when an account is first verified
 * (on creation for Google, on the confirmation link for email) and
 * `last_sign_in_at` on every sign-in. On a first sign-in the two are
 * seconds apart; for a known user they are days apart.
 */
function isFirstSignIn(user: User) {
  if (!user.email_confirmed_at || !user.last_sign_in_at) return false;
  const gap =
    Date.parse(user.last_sign_in_at) - Date.parse(user.email_confirmed_at);
  return Math.abs(gap) < 60_000;
}
