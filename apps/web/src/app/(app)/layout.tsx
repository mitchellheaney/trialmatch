import type { Metadata, Viewport } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { UserMenu } from "~/app/_components/auth/UserMenu";
import { archivo, publicSans } from "~/styles/fonts";
import { TRPCReactProvider } from "~/trpc/react";

import "~/styles/globals.css";

export const metadata: Metadata = {
  title: "TrialMatch",
  description:
    "Match a patient note to clinical trials, with a criterion-by-criterion explanation for each match.",
};

export const viewport: Viewport = {
  themeColor: "#eef2f6",
};

/**
 * Root layout for app screens. Each screen is one form sheet on the desk:
 * the header strip is the sheet's top row, and the demo notice runs above it
 * on every screen, as the guardrails require.
 */
export default function AppLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${archivo.variable} ${publicSans.variable} h-full antialiased`}
    >
      <body className="flex min-h-full flex-col">
        <div
          role="note"
          className="bg-ink px-4 py-2 text-center text-xs leading-5 text-paper"
        >
          <span className="field-label mr-1.5 text-paper/70">Important</span>
          Portfolio demo only. Not medical advice. Uses synthetic and TREC
          benchmark patients, never real patient data.
        </div>
        <div className="flex flex-1 flex-col sm:px-5 sm:py-6 lg:px-8 lg:py-10">
          <div className="mx-auto flex w-full max-w-[1120px] flex-1 flex-col border-rule-strong bg-paper shadow-[0_2px_4px_-2px_oklch(0.25_0.055_262/0.12),0_24px_60px_-24px_oklch(0.25_0.055_262/0.28)] sm:border">
            <header className="grid grid-cols-[auto_1fr_auto] border-b border-rule-strong">
              <Link
                href="/"
                className="flex items-center px-4 py-3 font-display text-xl font-extrabold tracking-[-0.01em] [font-stretch:85%] sm:px-6"
              >
                Trial<span className="text-pen">Match</span>
              </Link>
              <span aria-hidden="true" />
              {/* Reads the session; the rest of the page prerenders without it. */}
              <Suspense fallback={<div className="h-14" />}>
                <UserMenu />
              </Suspense>
            </header>
            <TRPCReactProvider>{children}</TRPCReactProvider>
          </div>
        </div>
      </body>
    </html>
  );
}
