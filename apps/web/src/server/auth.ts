import "server-only";

import { redirect } from "next/navigation";
import { connection } from "next/server";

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
