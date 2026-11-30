import type { Metadata } from "next";
import { Suspense } from "react";

import { AuthCard } from "~/app/_components/auth/AuthCard";
import { SignupForm } from "~/app/_components/auth/SignupForm";

export const metadata: Metadata = { title: "Sign up · TrialMatch" };

export default function SignupPage() {
  return (
    <AuthCard
      form="TM-03"
      title="Create an account"
      description="Sign up to save patients and follow trial matches."
    >
      {/* SignupForm reads ?next=, which is request data. */}
      <Suspense>
        <SignupForm />
      </Suspense>
    </AuthCard>
  );
}
