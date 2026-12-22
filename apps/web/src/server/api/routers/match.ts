import { TRPCError } from "@trpc/server";
import { z } from "zod";

import { MAX_NOTE_CHARS } from "~/lib/patientNote";
import { runMatch } from "~/server/agent";
import { createTRPCRouter, protectedProcedure } from "~/server/api/trpc";
import { checkRateLimit } from "~/server/rateLimit";

export const matchRouter = createTRPCRouter({
  /** Rank trials for a patient note. Rate limited to 10 per hour per user. */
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
      return runMatch(input.note);
    }),
});
