import "server-only";

import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";

import { env } from "~/env";

/**
 * Supabase client for Server Components, Server Actions and Route Handlers,
 * used for auth (reading and refreshing the session). Data goes through Kysely.
 * Create a new one per request. Verify the user with `auth.getClaims()`, never
 * `auth.getSession()`, which does not check the JWT.
 */
export async function createClient() {
  const cookieStore = await cookies();

  return createServerClient(
    env.NEXT_PUBLIC_SUPABASE_URL,
    env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
    {
      cookies: {
        getAll() {
          return cookieStore.getAll();
        },
        setAll(cookiesToSet) {
          try {
            for (const { name, value, options } of cookiesToSet) {
              cookieStore.set(name, value, options);
            }
          } catch {
            // Server Components cannot set cookies. The proxy refreshes the
            // session on every request, so this is safe to ignore there.
          }
        },
      },
    },
  );
}
