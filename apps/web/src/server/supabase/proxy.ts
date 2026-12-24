import { createServerClient } from "@supabase/ssr";
import { type NextRequest, NextResponse } from "next/server";

import { env } from "~/env";
import { safeNext } from "~/lib/safeNext";

/** Paths that need a signed-in user. Pages still re-check the session. */
const PROTECTED_PREFIXES = ["/account", "/history", "/match"];

/** Paths only for signed-out users; signed-in users are sent on. */
const GUEST_ONLY_PATHS = ["/login", "/signup"];

/**
 * Refresh the Supabase session cookies on every request and send signed-out
 * users away from protected pages, and signed-in users away from /login and
 * /signup. This is a convenience, not the security boundary: pages, actions
 * and route handlers verify the user themselves.
 */
export async function updateSession(request: NextRequest) {
  let response = NextResponse.next({ request });

  const supabase = createServerClient(
    env.NEXT_PUBLIC_SUPABASE_URL,
    env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
    {
      cookies: {
        getAll() {
          return request.cookies.getAll();
        },
        setAll(cookiesToSet, headers) {
          for (const { name, value } of cookiesToSet) {
            request.cookies.set(name, value);
          }
          response = NextResponse.next({ request });
          for (const { name, value, options } of cookiesToSet) {
            response.cookies.set(name, value, options);
          }
          // Stops CDNs caching a response that carries someone's session.
          for (const [key, value] of Object.entries(headers)) {
            response.headers.set(key, value);
          }
        },
      },
    },
  );

  // Do not run code between createServerClient and getClaims: getClaims is
  // what refreshes an expired session.
  const { data } = await supabase.auth.getClaims();
  const signedIn = Boolean(data?.claims);

  const { pathname, search } = request.nextUrl;
  const isProtected = PROTECTED_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`),
  );

  if (!signedIn && isProtected) {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    url.search = `?next=${encodeURIComponent(pathname + search)}`;
    return redirectWithCookies(url, response);
  }

  // A signed-in user on /login or /signup goes where the form would have
  // sent them after signing in: `?next=` if it is safe, else the default.
  // The landing CTA links to /signup?next=/match, so it lands on /match.
  if (signedIn && GUEST_ONLY_PATHS.includes(pathname)) {
    const target = safeNext(request.nextUrl.searchParams.get("next"));
    return redirectWithCookies(new URL(target, request.url), response);
  }

  return response;
}

/** Redirect, keeping any cookies getClaims cleared or refreshed. */
function redirectWithCookies(url: URL, response: NextResponse) {
  const redirect = NextResponse.redirect(url);
  for (const cookie of response.cookies.getAll()) {
    redirect.cookies.set(cookie);
  }
  return redirect;
}
