import "server-only";

import { CamelCasePlugin, Kysely, PostgresDialect } from "kysely";
import { Pool } from "pg";

import { env } from "~/env";

import type { DB } from "./types";

/**
 * Kysely over a direct Postgres connection. It connects as the database owner,
 * so row level security does not apply: every query must scope itself to the
 * signed-in user (`ctx.user.id` in protected tRPC procedures).
 *
 * Tables are snake_case in SQL and camelCase here (CamelCasePlugin, and
 * `kysely-codegen --camel-case` for the types).
 */
function createDb() {
  return new Kysely<DB>({
    dialect: new PostgresDialect({
      pool: new Pool({
        connectionString: env.DATABASE_URL,
        // Serverless functions each hold a pool; keep it small and let the
        // Supabase pooler do the multiplexing.
        max: env.NODE_ENV === "production" ? 3 : 10,
      }),
    }),
    plugins: [new CamelCasePlugin()],
    log: env.NODE_ENV === "development" ? ["error"] : [],
  });
}

// Reuse one pool across hot reloads in development.
const globalForDb = globalThis as unknown as { db?: Kysely<DB> };

export const db = globalForDb.db ?? createDb();

if (env.NODE_ENV !== "production") globalForDb.db = db;
