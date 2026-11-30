import type { Metadata } from "next";
import { Suspense } from "react";

import { AuthCard } from "~/app/_components/auth/AuthCard";
import { LoginForm } from "~/app/_components/auth/LoginForm";

export const metadata: Metadata = { title: "Log in · TrialMatch" };

export default function LoginPage() {
  return (
    <AuthCard
      form="TM-02"
      title="Log in"
      description="Welcome back. Log in to match patient notes to trials."
    >
      {/* LoginForm reads ?next=, which is request data. */}
      <Suspense>
        <LoginForm />
      </Suspense>
    </AuthCard>
  );
}
