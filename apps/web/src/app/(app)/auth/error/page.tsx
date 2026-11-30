import type { Metadata } from "next";

import { AuthCard } from "~/app/_components/auth/AuthCard";
import { Stamp } from "~/app/_components/ui/Stamp";

export const metadata: Metadata = { title: "Sign-in problem · TrialMatch" };

export default function AuthErrorPage() {
  return (
    <AuthCard
      form="TM-00"
      title="That link didn't work"
      description="Sign-in and confirmation links expire and can only be used once."
    >
      <div className="flex flex-wrap items-center gap-3">
        <Stamp href="/login">Back to log in</Stamp>
        <Stamp href="/signup" variant="outline">
          Sign up again
        </Stamp>
      </div>
    </AuthCard>
  );
}
