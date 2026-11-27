import { createBrowserClient } from "@supabase/ssr";

import { env } from "~/env";

/**
 * Supabase client for Client Components, used for auth only (sign-in, sign-up,
 * OAuth). Data goes through tRPC. Auth calls run from the browser so Supabase's
 * per-IP rate limits apply to the user, not to our servers.
 */
export function createClient() {
  return createBrowserClient(
    env.NEXT_PUBLIC_SUPABASE_URL,
    env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
  );
}
