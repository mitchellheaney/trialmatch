/**
 * tRPC setup: the request context, and the procedures routers are built from.
 * Routers live in `~/server/api/routers` and are registered in `root.ts`.
 */
import { initTRPC, TRPCError } from "@trpc/server";
import superjson from "superjson";
import { z, ZodError } from "zod";

import { getCurrentUser } from "~/server/auth";
import { db } from "~/server/db";

/**
 * Context for every call, from the API route and from Server Components.
 * `user` is verified with Supabase Auth's getClaims, or null when signed out.
 */
export const createTRPCContext = async (opts: { headers: Headers }) => {
  const user = await getCurrentUser();
  return { db, user, ...opts };
};

const t = initTRPC.context<typeof createTRPCContext>().create({
  transformer: superjson,
  errorFormatter({ shape, error }) {
    return {
      ...shape,
      data: {
        ...shape.data,
        zodError:
          error.cause instanceof ZodError ? z.flattenError(error.cause) : null,
      },
    };
  },
});

export const createCallerFactory = t.createCallerFactory;
export const createTRPCRouter = t.router;

/** Logs how long each procedure takes (and adds dev latency to expose waterfalls). */
const timingMiddleware = t.middleware(async ({ next, path }) => {
  const start = Date.now();

  if (t._config.isDev) {
    const waitMs = Math.floor(Math.random() * 400) + 100;
    await new Promise((resolve) => setTimeout(resolve, waitMs));
  }

  const result = await next();
  console.log(`[TRPC] ${path} took ${Date.now() - start}ms to execute`);
  return result;
});

/** Anyone can call it; `ctx.user` may be null. */
export const publicProcedure = t.procedure.use(timingMiddleware);

/**
 * Requires a signed-in user and narrows `ctx.user` to non-null. Kysely
 * bypasses RLS, so queries in these procedures must filter on `ctx.user.id`.
 */
export const protectedProcedure = publicProcedure.use(({ ctx, next }) => {
  if (!ctx.user) {
    throw new TRPCError({ code: "UNAUTHORIZED" });
  }
  return next({ ctx: { user: ctx.user } });
});
