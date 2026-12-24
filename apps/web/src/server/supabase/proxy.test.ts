import { NextRequest } from "next/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

const getClaims = vi.fn();

vi.mock("~/env", () => ({
  env: {
    NEXT_PUBLIC_SUPABASE_URL: "http://supabase.test",
    NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: "sb_publishable_test",
  },
}));
vi.mock("@supabase/ssr", () => ({
  createServerClient: () => ({ auth: { getClaims } }),
}));

const { updateSession } = await import("~/server/supabase/proxy");

function request(path: string) {
  return new NextRequest(new URL(path, "http://app.test"));
}

function signIn(signedIn: boolean) {
  getClaims.mockResolvedValue({
    data: signedIn ? { claims: { sub: "user-1" } } : null,
  });
}

beforeEach(() => getClaims.mockReset());

describe("updateSession", () => {
  it("sends a signed-out user from /account to /login with ?next=", async () => {
    signIn(false);
    const res = await updateSession(request("/account/settings?tab=1"));
    expect(res.status).toBe(307);
    expect(res.headers.get("location")).toBe(
      "http://app.test/login?next=%2Faccount%2Fsettings%3Ftab%3D1",
    );
  });

  it("sends a signed-out user from /match to /login with ?next=", async () => {
    signIn(false);
    const res = await updateSession(request("/match"));
    expect(res.headers.get("location")).toBe(
      "http://app.test/login?next=%2Fmatch",
    );
  });

  it("sends a signed-out user from a saved run to /login with ?next=", async () => {
    signIn(false);
    const res = await updateSession(
      request("/history/0b6f1a52-63a4-4a8e-9a39-0f2d8f5a9c11"),
    );
    expect(res.headers.get("location")).toBe(
      "http://app.test/login?next=%2Fhistory%2F0b6f1a52-63a4-4a8e-9a39-0f2d8f5a9c11",
    );
  });

  it("lets a signed-out user open /login", async () => {
    signIn(false);
    const res = await updateSession(request("/login"));
    expect(res.headers.get("location")).toBeNull();
  });

  it("does not treat /accounting as protected", async () => {
    signIn(false);
    const res = await updateSession(request("/accounting"));
    expect(res.headers.get("location")).toBeNull();
  });

  it.each(["/login", "/signup"])(
    "sends a signed-in user from %s to /match",
    async (path) => {
      signIn(true);
      const res = await updateSession(request(path));
      expect(res.headers.get("location")).toBe("http://app.test/match");
    },
  );

  it("sends a signed-in user to a safe ?next=", async () => {
    signIn(true);
    const res = await updateSession(request("/signup?next=/account"));
    expect(res.headers.get("location")).toBe("http://app.test/account");
  });

  it("ignores an off-site ?next=", async () => {
    signIn(true);
    const res = await updateSession(request("/login?next=//evil.com"));
    expect(res.headers.get("location")).toBe("http://app.test/match");
  });

  it.each(["/account", "/history", "/match"])(
    "lets a signed-in user open %s",
    async (path) => {
      signIn(true);
      const res = await updateSession(request(path));
      expect(res.headers.get("location")).toBeNull();
    },
  );
});
