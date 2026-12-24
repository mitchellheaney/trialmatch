import type { NotNull } from "kysely";
import { z } from "zod";

import type { RankedTrial } from "~/server/agent";
import { createTRPCRouter, protectedProcedure } from "~/server/api/trpc";

const LIST_LIMIT = 100;

export const historyRouter = createTRPCRouter({
  /** The signed-in user's saved runs, newest first, without their trials. */
  list: protectedProcedure.query(({ ctx }) =>
    ctx.db
      .selectFrom("matchRuns")
      .select(["id", "title", "createdAt", "trialCount"])
      .where("userId", "=", ctx.user.id)
      .orderBy("createdAt", "desc")
      .limit(LIST_LIMIT)
      .$narrowType<{ trialCount: NotNull }>()
      .execute(),
  ),

  /** One saved run with its note and ranked trials, or null if not the user's. */
  get: protectedProcedure
    .input(z.object({ id: z.uuid() }))
    .query(async ({ ctx, input }) => {
      const run = await ctx.db
        .selectFrom("matchRuns")
        .select(["id", "title", "createdAt", "note", "trials"])
        .where("id", "=", input.id)
        .where("userId", "=", ctx.user.id)
        .executeTakeFirst();
      if (!run) return null;
      // Only match.run writes this column, from the parsed agent response.
      return { ...run, trials: run.trials as RankedTrial[] };
    }),

  /** Deletes one of the user's saved runs; a missing or foreign id deletes nothing. */
  remove: protectedProcedure
    .input(z.object({ id: z.uuid() }))
    .mutation(async ({ ctx, input }) => {
      const result = await ctx.db
        .deleteFrom("matchRuns")
        .where("id", "=", input.id)
        .where("userId", "=", ctx.user.id)
        .executeTakeFirst();
      return { deleted: Number(result.numDeletedRows) > 0 };
    }),
});
