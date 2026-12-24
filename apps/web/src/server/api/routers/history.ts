import type { NotNull } from "kysely";
import { z } from "zod";

import { DEFAULT_PAGE_SIZE, PAGE_SIZES } from "~/lib/pagination";
import type { RankedTrial } from "~/server/agent";
import { createTRPCRouter, protectedProcedure } from "~/server/api/trpc";

export const historyRouter = createTRPCRouter({
  /** One page of the user's saved runs, newest first and without trials, plus the total. */
  list: protectedProcedure
    .input(
      z
        .object({
          page: z.int().min(1).default(1),
          pageSize: z.literal(PAGE_SIZES).default(DEFAULT_PAGE_SIZE),
        })
        .default({ page: 1, pageSize: DEFAULT_PAGE_SIZE }),
    )
    .query(async ({ ctx, input: { page, pageSize } }) => {
      const [runs, count] = await Promise.all([
        ctx.db
          .selectFrom("matchRuns")
          .select(["id", "title", "createdAt", "trialCount"])
          .where("userId", "=", ctx.user.id)
          // The id breaks ties so no run lands on two pages or none.
          .orderBy("createdAt", "desc")
          .orderBy("id", "desc")
          .limit(pageSize)
          .offset((page - 1) * pageSize)
          .$narrowType<{ trialCount: NotNull }>()
          .execute(),
        ctx.db
          .selectFrom("matchRuns")
          .select((eb) => eb.fn.countAll<string>().as("total"))
          .where("userId", "=", ctx.user.id)
          .executeTakeFirstOrThrow(),
      ]);
      // Postgres returns count(*) as a bigint, which pg hands over as a string.
      return { runs, total: Number(count.total), page, pageSize };
    }),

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
