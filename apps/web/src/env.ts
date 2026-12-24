import { createEnv } from "@t3-oss/env-nextjs";
import { z } from "zod";

/**
 * Typed, validated environment variables. Import `env` from `~/env` instead of
 * reading `process.env`, so a missing or malformed variable fails the build
 * (next.config.ts imports this file) rather than a request at runtime.
 */
export const env = createEnv({
  /** Server-only. Never sent to the browser; reading one there throws. */
  server: {
    // Postgres for Kysely. Locally the Supabase stack; on Vercel the Supabase
    // transaction pooler (port 6543).
    DATABASE_URL: z.url(),
    // The matching agent (apps/agent): its base URL, and the shared secret it
    // checks on every call.
    AGENT_URL: z.url(),
    AGENT_TOKEN: z.string().min(1),
    NODE_ENV: z
      .enum(["development", "test", "production"])
      .default("development"),
  },

  /** Exposed to the browser, so they must be prefixed with NEXT_PUBLIC_. */
  client: {
    NEXT_PUBLIC_SUPABASE_URL: z.url(),
    NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: z
      .string()
      .startsWith("sb_publishable_"),
    // Google's web OAuth client ID. When set, "Continue with Google" is
    // Google's own button; unset (preview deployments), it falls back to
    // Supabase's OAuth redirect.
    NEXT_PUBLIC_GOOGLE_CLIENT_ID: z.string().min(1).optional(),
  },

  // Next.js only inlines NEXT_PUBLIC_ variables that are referenced in full.
  runtimeEnv: {
    DATABASE_URL: process.env.DATABASE_URL,
    AGENT_URL: process.env.AGENT_URL,
    AGENT_TOKEN: process.env.AGENT_TOKEN,
    NODE_ENV: process.env.NODE_ENV,
    NEXT_PUBLIC_SUPABASE_URL: process.env.NEXT_PUBLIC_SUPABASE_URL,
    NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY:
      process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
    NEXT_PUBLIC_GOOGLE_CLIENT_ID: process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID,
  },

  /** `SKIP_ENV_VALIDATION=1 pnpm build` builds without real values (e.g. CI). */
  skipValidation: !!process.env.SKIP_ENV_VALIDATION,
  emptyStringAsUndefined: true,
});
