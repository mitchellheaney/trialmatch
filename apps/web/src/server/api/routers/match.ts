import { TRPCError } from "@trpc/server";
import type { Kysely } from "kysely";
import { z } from "zod";

import { matchTitle } from "~/lib/matchTitle";
import { MAX_NOTE_CHARS } from "~/lib/patientNote";
import { indexRefreshedAt, runMatch, warmAgent } from "~/server/agent";
import { createTRPCRouter, protectedProcedure } from "~/server/api/trpc";
import type { DB } from "~/server/db/types";
import {
  type CachedRun,
  findCachedRun,
  noteKey,
  predatesIndex,
  saveCachedRun,
} from "~/server/matchCache";
import { checkRateLimit } from "~/server/rateLimit";

/** Save a finished run to the user's history and return its id. */
function saveRun(db: Kysely<DB>, userId: string, note: string, run: CachedRun) {
  return db
    .insertInto("matchRuns")
    .values({
      userId,
      agentRunId: run.agentRunId,
      title: run.title,
      note,
      // node-postgres sends a JS array as a Postgres array, not JSON.
      trials: JSON.stringify(run.trials),
    })
    .returning("id")
    .executeTakeFirstOrThrow();
}

// The cache only saves money, so its failures never fail a run. The log
// names neither the note nor its hash.
function logCacheFailure(step: "lookup" | "save") {
  return () => {
    console.error(`[match] cache ${step} failed`);
    return null;
  };
}

export const matchRouter = createTRPCRouter({
  /**
   * Start the agent's GPU while the user writes a note, so their run skips
   * the cold start. Fire and forget: a rate-limited call does nothing.
   */
  warm: protectedProcedure.mutation(async ({ ctx }) => {
    if (await checkRateLimit(ctx.db, ctx.user.id, "warm_gpu")) {
      await warmAgent();
    }
  }),
  /**
   * Rank trials for a patient note and save the run, note included, to the
   * user's history, returning its id. Rate limited to 10 per hour per user.
   * A note identical to one matched in the last day, on the current trial
   * index, reuses that result instead of paying the agent again.
   */
  run: protectedProcedure
    .input(z.object({ note: z.string().trim().min(1).max(MAX_NOTE_CHARS) }))
    .mutation(async ({ ctx, input }) => {
      // Reused runs count too, so replaying one note cannot fill the table.
      if (!(await checkRateLimit(ctx.db, ctx.user.id, "match"))) {
        throw new TRPCError({
          code: "TOO_MANY_REQUESTS",
          message:
            "You've used all 10 match runs for this hour. Try again later.",
        });
      }
      const key = noteKey(input.note);
      const cached = await findCachedRun(ctx.db, key).catch(
        logCacheFailure("lookup"),
      );
      // Asked only on a hit, so a new note never waits on /index-status.
      if (
        cached &&
        !predatesIndex(cached.createdAt, await indexRefreshedAt())
      ) {
        return saveRun(ctx.db, ctx.user.id, input.note, cached);
      }
      const { runId, patient, trials } = await runMatch(input.note);
      const run = { agentRunId: runId, title: matchTitle(patient), trials };
      const saved = await saveRun(ctx.db, ctx.user.id, input.note, run);
      await saveCachedRun(ctx.db, key, run).catch(logCacheFailure("save"));
      return saved;
    }),
});
