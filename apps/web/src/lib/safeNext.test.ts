import { describe, expect, it } from "vitest";

import { safeNext } from "~/lib/safeNext";

describe("safeNext", () => {
  it.each([
    ["/match", "/match"],
    ["/account?tab=profile", "/account?tab=profile"],
    ["/match#results", "/match#results"],
    ["/a/../account", "/account"],
  ])("keeps the same-site path %s", (value, expected) => {
    expect(safeNext(value)).toBe(expected);
  });

  it.each([null, undefined, ""])("defaults to /match for %s", (value) => {
    expect(safeNext(value)).toBe("/match");
  });

  it.each([
    "https://evil.com",
    "evil.com",
    "//evil.com",
    "/\\evil.com",
    "/\t/evil.com",
    "/..//evil.com",
    "javascript:alert(1)",
  ])("rejects the off-site target %s", (value) => {
    expect(safeNext(value)).toBe("/match");
  });
});
