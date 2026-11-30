import { type NextRequest, NextResponse } from "next/server";

import { postSignInPath } from "~/server/auth";
import { createClient } from "~/server/supabase/server";

/** Google OAuth returns here with a one-time code to swap for a session. */
export async function GET(request: NextRequest) {
  const { searchParams, origin } = request.nextUrl;
  const code = searchParams.get("code");
  const requested = searchParams.get("next");

  if (code) {
    const supabase = await createClient();
    const { data, error } = await supabase.auth.exchangeCodeForSession(code);
    if (!error) {
      const next = postSignInPath(data.user, requested);
      return NextResponse.redirect(new URL(next, origin));
    }
  }

  return NextResponse.redirect(new URL("/auth/error", origin));
}
