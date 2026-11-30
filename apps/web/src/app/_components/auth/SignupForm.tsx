"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { type FormEvent, useState } from "react";

import { AuthDivider } from "~/app/_components/auth/AuthDivider";
import { GoogleButton } from "~/app/_components/auth/GoogleButton";
import { Button } from "~/app/_components/ui/Button";
import { FormMessage } from "~/app/_components/ui/FormMessage";
import { Input } from "~/app/_components/ui/Input";
import { Label } from "~/app/_components/ui/Label";
import { safeNext } from "~/lib/safeNext";
import { createClient } from "~/lib/supabase/client";

const MIN_PASSWORD_LENGTH = 8;

export function SignupForm() {
  const router = useRouter();
  const next = safeNext(useSearchParams().get("next"));
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sentTo, setSentTo] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email"));
    setPending(true);
    setError(null);

    const { data, error } = await createClient().auth.signUp({
      email,
      password: String(form.get("password")),
      options: {
        // The confirmation email links back to this origin, so local and
        // preview deployments confirm against themselves.
        emailRedirectTo: new URL(
          "/auth/confirm",
          window.location.origin,
        ).toString(),
        data: { full_name: String(form.get("fullName")).trim() },
      },
    });

    setPending(false);
    if (error) {
      setError(signupErrorMessage(error.code));
      return;
    }
    // A session means email confirmation is off for this project.
    // A new account starts on the account page, like the auth callbacks.
    if (data.session) {
      router.replace("/account");
      router.refresh();
      return;
    }
    setSentTo(email);
  }

  if (sentTo) {
    return (
      <FormMessage tone="success">
        Check {sentTo} for a confirmation link. It finishes setting up your
        account.
      </FormMessage>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      <GoogleButton next={next} />
      <AuthDivider />
      <form onSubmit={onSubmit} className="flex flex-col gap-5">
        <div className="flex flex-col gap-2">
          <Label htmlFor="fullName">Name</Label>
          <Input
            id="fullName"
            name="fullName"
            autoComplete="name"
            maxLength={100}
            required
          />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="email">Email</Label>
          <Input
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            required
          />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="password">Password</Label>
          <Input
            id="password"
            name="password"
            type="password"
            autoComplete="new-password"
            minLength={MIN_PASSWORD_LENGTH}
            aria-describedby="password-hint"
            required
          />
          <p id="password-hint" className="copy-fine">
            At least {MIN_PASSWORD_LENGTH} characters.
          </p>
        </div>
        {error && <FormMessage tone="error">{error}</FormMessage>}
        <Button type="submit" disabled={pending} className="w-full">
          {pending ? "Creating account…" : "Create account"}
        </Button>
      </form>
      <p className="text-sm text-ink-muted">
        Already have an account?{" "}
        <Link
          href={`/login?next=${encodeURIComponent(next)}`}
          className="font-semibold text-pen underline hover:text-pen-hover"
        >
          Log in
        </Link>
      </p>
    </div>
  );
}

function signupErrorMessage(code: string | undefined): string {
  switch (code) {
    case "weak_password":
      return `Choose a stronger password (at least ${MIN_PASSWORD_LENGTH} characters).`;
    case "user_already_exists":
    case "email_exists":
      return "An account with this email already exists. Log in instead.";
    case "over_email_send_rate_limit":
    case "over_request_rate_limit":
      return "Too many sign-ups right now. Wait a few minutes and try again.";
    case "signup_disabled":
      return "Sign-ups are closed at the moment.";
    default:
      return "Couldn't create your account. Try again in a moment.";
  }
}
