import { TRPCError } from "@trpc/server";
import { z } from "zod";

import { matchTitle } from "~/lib/matchTitle";
import { MAX_NOTE_CHARS } from "~/lib/patientNote";
import { runMatch, warmAgent } from "~/server/agent";
import { createTRPCRouter, protectedProcedure } from "~/server/api/trpc";
import { checkRateLimit } from "~/server/rateLimit";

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
   */
  run: protectedProcedure
    .input(z.object({ note: z.string().trim().min(1).max(MAX_NOTE_CHARS) }))
    .mutation(async ({ ctx, input }) => {
      if (!(await checkRateLimit(ctx.db, ctx.user.id, "match"))) {
        throw new TRPCError({
          code: "TOO_MANY_REQUESTS",
          message:
            "You've used all 10 match runs for this hour. Try again later.",
        });
      }
      const { runId, patient, trials } = await runMatch(input.note);
      return ctx.db
        .insertInto("matchRuns")
        .values({
          userId: ctx.user.id,
          agentRunId: runId,
          title: matchTitle(patient),
          note: input.note,
          // node-postgres sends a JS array as a Postgres array, not JSON.
          trials: JSON.stringify(trials),
        })
        .returning("id")
        .executeTakeFirstOrThrow();
    }),
});
