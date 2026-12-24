import { describe, expect, it } from "vitest";

import { createSignInNonce, sha256Hex } from "~/lib/nonce";

describe("sha256Hex", () => {
  it("matches the FIPS 180-2 test vector for 'abc'", async () => {
    expect(await sha256Hex("abc")).toBe(
      "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    );
  });
});

describe("createSignInNonce", () => {
  it("returns a 64-character hex nonce and its SHA-256 hash", async () => {
    const nonce = await createSignInNonce();
    expect(nonce.raw).toMatch(/^[0-9a-f]{64}$/);
    expect(nonce.hashed).toBe(await sha256Hex(nonce.raw));
  });

  it("returns a different nonce each time", async () => {
    const [a, b] = await Promise.all([
      createSignInNonce(),
      createSignInNonce(),
    ]);
    expect(a.raw).not.toBe(b.raw);
  });
});
