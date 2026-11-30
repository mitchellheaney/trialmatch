import type { EmailOtpType } from "@supabase/supabase-js";
import { type NextRequest, NextResponse } from "next/server";

import { postSignInPath } from "~/server/auth";
import { createClient } from "~/server/supabase/server";

const EMAIL_OTP_TYPES = new Set<EmailOtpType>([
  "signup",
  "email",
  "invite",
  "magiclink",
  "recovery",
  "email_change",
]);

/**
 * Links in Supabase auth emails land here in one of two shapes:
 *
 * - `?token_hash=...&type=...` from our custom template
 *   (supabase/templates/confirmation.html). Works in any browser.
 * - `?code=...` from Supabase's default template, used on the hosted project
 *   until custom SMTP is set up (templates cannot be edited before that).
 *   The PKCE code only exchanges in the browser that signed up, because the
 *   code verifier is in that browser's cookies.
 */
export async function GET(request: NextRequest) {
  const { searchParams, origin } = request.nextUrl;
  const tokenHash = searchParams.get("token_hash");
  const type = searchParams.get("type") as EmailOtpType | null;
  const code = searchParams.get("code");
  const requested = searchParams.get("next");

  if (tokenHash && type && EMAIL_OTP_TYPES.has(type)) {
    const supabase = await createClient();
    const { data, error } = await supabase.auth.verifyOtp({
      type,
      token_hash: tokenHash,
    });
    if (!error) {
      const next = postSignInPath(data.user, requested);
      return NextResponse.redirect(new URL(next, origin));
    }
  } else if (code) {
    const supabase = await createClient();
    const { data, error } = await supabase.auth.exchangeCodeForSession(code);
    if (!error) {
      const next = postSignInPath(data.user, requested);
      return NextResponse.redirect(new URL(next, origin));
    }
  }

  return NextResponse.redirect(new URL("/auth/error", origin));
}
