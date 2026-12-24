import "server-only";

import { type Kysely, sql } from "kysely";

import type { DB } from "~/server/db/types";

/** Actions with a limit defined in private.check_rate_limit (SQL). */
export type RateLimitAction = "update_profile" | "match" | "warm_gpu";

/**
 * Record one use of `action` by `userId`. Returns false once the user's limit
 * for the current window is used up. Only call it with a verified user id
 * (`ctx.user.id`). Fails closed: a database error throws.
 */
export async function checkRateLimit(
  db: Kysely<DB>,
  userId: string,
  action: RateLimitAction,
): Promise<boolean> {
  const { rows } = await sql<{ allowed: boolean }>`
    select private.check_rate_limit(${userId}::uuid, ${action}) as allowed
  `.execute(db);
  return rows[0]?.allowed === true;
}
