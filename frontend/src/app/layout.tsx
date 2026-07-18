import type { Metadata } from "next";
import { Space_Grotesk, IBM_Plex_Sans } from "next/font/google";
import { Providers } from "@/components/providers";
import "./globals.css";

const display = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-display",
});

const sans = IBM_Plex_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-sans",
});

export const metadata: Metadata = {
  title: "SupportPilot AI — Enterprise AI Support Copilot",
  description: "Multi-agent AI copilot that helps support teams diagnose issues, search docs, and ship fixes faster.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${display.variable} ${sans.variable} font-[family-name:var(--font-sans)] antialiased bg-background text-zinc-900 dark:text-zinc-50`}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
