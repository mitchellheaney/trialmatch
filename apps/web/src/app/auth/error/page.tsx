import type { Metadata } from "next";
import Link from "next/link";

import { AuthCard } from "~/app/_components/auth/AuthCard";

export const metadata: Metadata = { title: "Sign-in problem · TrialMatch" };

export default function AuthErrorPage() {
  return (
    <AuthCard
      title="That link didn't work"
      description="Sign-in and confirmation links expire and can only be used once."
    >
      <div className="flex flex-col gap-3 text-center text-sm">
        <Link
          href="/login"
          className="font-medium text-accent hover:text-accent-hover"
        >
          Back to log in
        </Link>
        <Link href="/signup" className="text-muted hover:text-foreground">
          Sign up again
        </Link>
      </div>
    </AuthCard>
  );
}
