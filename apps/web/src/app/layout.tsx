import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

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
      <body className="min-h-full flex flex-col">
        <div
          role="note"
          className="bg-amber-50 px-4 py-2 text-center text-sm text-amber-900 dark:bg-amber-950 dark:text-amber-100"
        >
          Portfolio demo only. Not medical advice. Uses synthetic and TREC
          benchmark patients, never real patient data.
        </div>
        <header className="border-b border-black/10 px-6 py-4 dark:border-white/10">
          <span className="text-lg font-semibold tracking-tight">
            TrialMatch
          </span>
        </header>
        {children}
      </body>
    </html>
  );
}
