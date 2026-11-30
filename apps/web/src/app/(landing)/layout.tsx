import type { Metadata, Viewport } from "next";
import { archivo, publicSans } from "~/styles/fonts";

import "~/styles/landing.css";

export const metadata: Metadata = {
  title: "TrialMatch: every criterion checked, every answer shown",
  description:
    "Paste a patient note. TrialMatch ranks recruiting clinical trials and fills in the eligibility checklist for each one, quoting the line of the note behind every verdict.",
  openGraph: {
    title: "TrialMatch",
    description:
      "Clinical trial pre-screening that shows its reasoning: every inclusion and exclusion criterion checked against the patient note.",
    type: "website",
  },
};

export const viewport: Viewport = {
  themeColor: "#eef2f6",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html
      lang="en"
      className={`${archivo.variable} ${publicSans.variable} antialiased`}
    >
      <body>{children}</body>
    </html>
  );
}
