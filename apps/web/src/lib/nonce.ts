/**
 * A one-time nonce for Google sign-in. Google puts `hashed` in the ID token;
 * Supabase hashes `raw` itself and checks the two match, so a stolen token
 * cannot be replayed without the raw value.
 */
export type SignInNonce = { raw: string; hashed: string };

/** Lowercase hex SHA-256 of a UTF-8 string, the form Supabase compares. */
export async function sha256Hex(value: string): Promise<string> {
  const digest = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(value),
  );
  return toHex(new Uint8Array(digest));
}

/** A fresh 32-byte random nonce and its SHA-256 hex digest. */
export async function createSignInNonce(): Promise<SignInNonce> {
  const raw = toHex(crypto.getRandomValues(new Uint8Array(32)));
  return { raw, hashed: await sha256Hex(raw) };
}

function toHex(bytes: Uint8Array): string {
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join(
    "",
  );
}
