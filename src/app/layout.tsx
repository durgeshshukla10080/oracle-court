import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "Oracle Court - adversarial validation of coding tasks",
  description: "Structured specs, independent oracles, property-based tests, breakers, cheaters and a trust ledger - no Docker.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[#f3efe6] text-stone-900 antialiased">
        <header className="border-b border-stone-300 bg-[#f3efe6]/90">
          <nav className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
            <Link href="/" className="flex items-center gap-2 font-serif text-xl font-bold tracking-tight">
              <span aria-hidden className="text-2xl">&#9878;</span> Oracle Court
            </Link>
            <div className="flex items-center gap-6 text-sm font-medium text-stone-700">
              <Link href="/" className="hover:text-stone-950">Ledger</Link>
              <Link href="/method" className="hover:text-stone-950">Method &amp; sandbox</Link>
              <a href="/api/report" className="hover:text-stone-950">Static report</a>
            </div>
          </nav>
        </header>
        {children}
        <footer className="mx-auto max-w-6xl px-6 py-10 text-xs text-stone-500">
          Python, pytest, Hypothesis, ast, subprocess, virtualenv, SQLite, static HTML. Process-level isolation only - see Method &amp; sandbox.
        </footer>
      </body>
    </html>
  );
}
