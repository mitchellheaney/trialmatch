import "server-only";

import { createHash } from "node:crypto";

import { type Kysely, sql } from "kysely";

import type { RankedTrial } from "~/server/agent";
import type { DB } from "~/server/db/types";

const MAX_AGE_MS = 24 * 60 * 60 * 1000;

/** A finished match, reusable for an identical note by any user. */
export type CachedRun = {
  agentRunId: string;
  title: string;
  trials: RankedTrial[];
};

/** The cache key for a note: the SHA-256 of its text as lowercase hex. */
export function noteKey(note: string): string {
  return createHash("sha256").update(note).digest("hex");
}

/**
 * Whether a run cached at `createdAt` ranked an older trial index than the
 * live one (`indexRefreshedAt`, null when unknown).
 */
export function predatesIndex(
  createdAt: Date,
  indexRefreshedAt: string | null,
): boolean {
  return indexRefreshedAt !== null && createdAt <= new Date(indexRefreshedAt);
}

/** The run cached under `key` in the last day, with when, or null. */
export async function findCachedRun(
  db: Kysely<DB>,
  key: string,
): Promise<(CachedRun & { createdAt: Date }) | null> {
  const dayAgo = new Date(Date.now() - MAX_AGE_MS);
  const { rows } = await sql<CachedRun & { createdAt: Date }>`
    select agent_run_id as "agentRunId", title, trials, created_at as "createdAt"
    from private.match_cache
    where note_sha256 = ${key} and created_at > ${dayAgo}
  `.execute(db);
  return rows[0] ?? null;
}

/** Cache `run` under `key`, replacing any older entry and restarting its age. */
export async function saveCachedRun(
  db: Kysely<DB>,
  key: string,
  run: CachedRun,
): Promise<void> {
  // node-postgres sends a JS array as a Postgres array, not JSON.
  await sql`
    insert into private.match_cache (note_sha256, agent_run_id, title, trials)
    values (${key}, ${run.agentRunId}, ${run.title}, ${JSON.stringify(run.trials)})
    on conflict (note_sha256) do update set
      agent_run_id = excluded.agent_run_id,
      title = excluded.title,
      trials = excluded.trials,
      created_at = now()
  `.execute(db);
}
