import type { User } from "@supabase/supabase-js";
import { describe, expect, it, vi } from "vitest";

// auth.ts imports the cookie-based Supabase client, which needs env vars and
// a request. postSignInPath does not use it.
vi.mock("~/server/supabase/server", () => ({ createClient: vi.fn() }));

const { postSignInPath } = await import("~/server/auth");

function user(emailConfirmedAt?: string, lastSignInAt?: string): User {
  return {
    id: "00000000-0000-0000-0000-000000000000",
    app_metadata: {},
    user_metadata: {},
    aud: "authenticated",
    created_at: "2026-01-01T00:00:00Z",
    email_confirmed_at: emailConfirmedAt,
    last_sign_in_at: lastSignInAt,
  };
}

describe("postSignInPath", () => {
  it("sends a first sign-in to /account, ignoring ?next=", () => {
    const fresh = user("2026-11-30T10:00:00Z", "2026-11-30T10:00:02Z");
    expect(postSignInPath(fresh, "/match")).toBe("/account");
  });

  it("sends a known user to the requested page", () => {
    const known = user("2026-11-01T10:00:00Z", "2026-11-30T10:00:00Z");
    expect(postSignInPath(known, "/account?tab=profile")).toBe(
      "/account?tab=profile",
    );
  });

  it("sends a known user to /match by default", () => {
    const known = user("2026-11-01T10:00:00Z", "2026-11-30T10:00:00Z");
    expect(postSignInPath(known, null)).toBe("/match");
  });

  it("never follows an off-site ?next=", () => {
    const known = user("2026-11-01T10:00:00Z", "2026-11-30T10:00:00Z");
    expect(postSignInPath(known, "//evil.com")).toBe("/match");
  });

  it("treats a user with missing timestamps as known", () => {
    expect(postSignInPath(user(), null)).toBe("/match");
    expect(postSignInPath(null, null)).toBe("/match");
  });
});
