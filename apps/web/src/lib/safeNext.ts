const DEFAULT_NEXT = "/account";

/**
 * Return `value` if it is a same-site path, otherwise the default. Used for
 * every `?next=` redirect so links like `/login?next=//evil.com` cannot send
 * users off-site after they sign in.
 */
export function safeNext(value: string | null | undefined): string {
  if (!value || !value.startsWith("/")) return DEFAULT_NEXT;
  // Protocol-relative (//host), backslash tricks (/\host) and control
  // characters, which browsers strip before parsing (/\t/host).
  if (value.startsWith("//") || /[\\\u0000-\u001f\u007f]/.test(value)) {
    return DEFAULT_NEXT;
  }

  const base = "http://trialmatch.invalid";
  try {
    const url = new URL(value, base);
    const path = url.pathname + url.search + url.hash;
    // Dot segments can normalise into a protocol-relative URL: /..//host.
    if (url.origin !== base || path.startsWith("//")) return DEFAULT_NEXT;
    return path;
  } catch {
    return DEFAULT_NEXT;
  }
}
