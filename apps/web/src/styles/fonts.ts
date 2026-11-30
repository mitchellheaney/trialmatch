import { Archivo, Public_Sans } from "next/font/google";

/**
 * The product's two faces, shared by both root layouts: Archivo (with its
 * width axis) for display, labels and stamps; Public Sans for reading.
 */
export const archivo = Archivo({
  variable: "--font-archivo",
  subsets: ["latin"],
  axes: ["wdth"],
  // MarginNote sets Archivo in italic; load the real italics.
  style: ["normal", "italic"],
});

export const publicSans = Public_Sans({
  variable: "--font-public-sans",
  subsets: ["latin"],
});
