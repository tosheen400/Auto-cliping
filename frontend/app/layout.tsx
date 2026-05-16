import "./globals.css";
import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Auto-Clipping",
  description: "AI-powered auto-clipping with subtitles, hooks, and a manual editor.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <header className="border-b border-border">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
            <Link href="/" className="text-lg font-semibold tracking-tight">
              <span className="text-accent">Auto</span>-Clipping
            </Link>
            <nav className="flex gap-6 text-sm text-white/70">
              <Link href="/" className="hover:text-white">Upload</Link>
              <Link href="/jobs" className="hover:text-white">Jobs</Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-6 py-10">{children}</main>
      </body>
    </html>
  );
}
