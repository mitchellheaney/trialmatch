import { profileRouter } from "~/server/api/routers/profile";
import { createCallerFactory, createTRPCRouter } from "~/server/api/trpc";

/** The app's API. Register every router in `~/server/api/routers` here. */
export const appRouter = createTRPCRouter({
  profile: profileRouter,
});

export type AppRouter = typeof appRouter;

/** Server-side caller, e.g. `createCaller(ctx).profile.me()`. */
export const createCaller = createCallerFactory(appRouter);
