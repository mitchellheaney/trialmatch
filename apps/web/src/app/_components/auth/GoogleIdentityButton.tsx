"use client";

import Script from "next/script";
import { useRef, useState } from "react";

import { FormMessage } from "~/app/_components/ui/FormMessage";
import { createSignInNonce } from "~/lib/nonce";
import { safeNext } from "~/lib/safeNext";
import { createClient } from "~/lib/supabase/client";

const UNAVAILABLE =
  "Google sign-in is unavailable right now. Try email instead.";

// Google renders its button at 200 to 400 px wide.
const MIN_WIDTH = 200;
const MAX_WIDTH = 400;

// The parts of Google Identity Services this button uses, from
// https://developers.google.com/identity/gsi/web/reference/js-reference
type GoogleIdentity = {
  initialize(config: {
    client_id: string;
    callback: (response: { credential: string }) => void;
    nonce: string;
    ux_mode: "popup";
    use_fedcm_for_button: boolean;
  }): void;
  renderButton(
    parent: HTMLElement,
    options: {
      type: "standard";
      theme: "outline";
      size: "large";
      text: "continue_with";
      shape: "rectangular";
      logo_alignment: "left";
      width: string;
    },
  ): void;
};

function googleIdentity(): GoogleIdentity | undefined {
  return (window as { google?: { accounts?: { id?: GoogleIdentity } } }).google
    ?.accounts?.id;
}

/**
 * Google's own "Continue with Google" button. Its pop-up hands back an ID
 * token that Supabase exchanges for a session, so no redirect goes through
 * supabase.co and Google's account chooser names this site.
 */
export function GoogleIdentityButton({
  clientId,
  next,
}: {
  clientId: string;
  next: string;
}) {
  const slot = useRef<HTMLDivElement>(null);
  const [error, setError] = useState<string | null>(null);

  async function renderButton() {
    const parent = slot.current;
    if (!parent) return;
    const id = googleIdentity();
    if (!id) {
      setError(UNAVAILABLE);
      return;
    }

    const nonce = await createSignInNonce();
    id.initialize({
      client_id: clientId,
      nonce: nonce.hashed,
      ux_mode: "popup",
      // Chrome 125+ shows its own account dialog instead of a pop-up
      // window, which pop-up blockers stop. Other browsers keep the pop-up.
      use_fedcm_for_button: true,
      callback: ({ credential }) => void signIn(credential, nonce.raw),
    });
    const width = Math.min(Math.max(parent.offsetWidth, MIN_WIDTH), MAX_WIDTH);
    id.renderButton(parent, {
      type: "standard",
      theme: "outline",
      size: "large",
      text: "continue_with",
      shape: "rectangular",
      logo_alignment: "left",
      width: String(width),
    });
  }

  async function signIn(token: string, rawNonce: string) {
    setError(null);
    const { error } = await createClient().auth.signInWithIdToken({
      provider: "google",
      token,
      nonce: rawNonce,
    });
    if (error) {
      console.error("[auth] Google sign-in failed:", error.message);
      setError(UNAVAILABLE);
      return;
    }
    // A full page load, so Server Components render with the new session.
    window.location.assign(safeNext(next));
  }

  return (
    <div className="flex flex-col gap-2">
      <Script
        src="https://accounts.google.com/gsi/client"
        strategy="afterInteractive"
        onReady={() => void renderButton()}
        onError={() => setError(UNAVAILABLE)}
      />
      {/* Holds the large button's 40px height while the script loads. */}
      <div ref={slot} className="min-h-10 w-full" />
      {error && <FormMessage tone="error">{error}</FormMessage>}
    </div>
  );
}
