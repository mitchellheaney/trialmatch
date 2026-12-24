import { GoogleIdentityButton } from "~/app/_components/auth/GoogleIdentityButton";
import { GoogleRedirectButton } from "~/app/_components/auth/GoogleRedirectButton";
import { env } from "~/env";

/**
 * "Continue with Google". With a Google client ID it is Google's own button,
 * so Google names this site; without one (preview deployments, whose random
 * domains Google cannot allow as origins) it is Supabase's OAuth redirect.
 */
export function GoogleButton({ next }: { next: string }) {
  const clientId = env.NEXT_PUBLIC_GOOGLE_CLIENT_ID;
  return clientId ? (
    <GoogleIdentityButton clientId={clientId} next={next} />
  ) : (
    <GoogleRedirectButton next={next} />
  );
}
