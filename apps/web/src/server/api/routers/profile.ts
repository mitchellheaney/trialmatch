import { TRPCError } from "@trpc/server";
import { z } from "zod";

import { createTRPCRouter, protectedProcedure } from "~/server/api/trpc";
import { checkRateLimit } from "~/server/rateLimit";

export const profileRouter = createTRPCRouter({
  /** The signed-in user's profile. */
  me: protectedProcedure.query(async ({ ctx }) => {
    const profile = await ctx.db
      .selectFrom("profiles")
      .select(["email", "fullName", "avatarUrl"])
      .where("id", "=", ctx.user.id)
      .executeTakeFirst();
    return profile ?? null;
  }),

  /** Change the display name. Rate limited to 10 per minute per user. */
  update: protectedProcedure
    .input(z.object({ fullName: z.string().trim().min(1).max(100) }))
    .mutation(async ({ ctx, input }) => {
      if (!(await checkRateLimit(ctx.db, ctx.user.id, "update_profile"))) {
        throw new TRPCError({
          code: "TOO_MANY_REQUESTS",
          message: "Too many updates. Try again in a minute.",
        });
      }

      return ctx.db
        .updateTable("profiles")
        .set({ fullName: input.fullName })
        .where("id", "=", ctx.user.id)
        .returning(["fullName"])
        .executeTakeFirstOrThrow();
    }),
});
