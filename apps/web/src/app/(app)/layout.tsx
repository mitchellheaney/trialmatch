import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import { Suspense } from "react";

import { UserMenu } from "~/app/_components/auth/UserMenu";
import { TRPCReactProvider } from "~/trpc/react";

import "~/styles/globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "TrialMatch",
  description:
    "Match a patient note to clinical trials, with a criterion-by-criterion explanation for each match.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="flex min-h-full flex-col">
        <div
          role="note"
          className="bg-notice-soft px-4 py-2 text-center text-sm text-notice"
        >
          Portfolio demo only. Not medical advice. Uses synthetic and TREC
          benchmark patients, never real patient data.
        </div>
        <header className="border-b border-border bg-surface">
          <div className="mx-auto flex w-full max-w-3xl items-center justify-between gap-4 px-6 py-3">
            <Link href="/" className="text-lg font-semibold tracking-tight">
              Trial<span className="text-accent">Match</span>
            </Link>
            {/* Reads the session; the rest of the page prerenders without it. */}
            <Suspense fallback={<div className="h-8" />}>
              <UserMenu />
            </Suspense>
          </div>
        </header>
        <TRPCReactProvider>{children}</TRPCReactProvider>
      </body>
    </html>
  );
}
