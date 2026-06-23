import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Wedding Concierge",
  description: "A private, EU-data-resident wedding planning & keepsake assistant.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="border-b border-stone-200 bg-white/70 backdrop-blur sticky top-0 z-10">
          <nav className="mx-auto flex max-w-5xl items-center justify-between px-5 py-3">
            <Link href="/" className="font-semibold tracking-tight text-stone-800">
              Wedding&nbsp;Concierge
            </Link>
            <div className="flex items-center gap-5 text-sm">
              <Link href="/" className="text-stone-600 hover:text-stone-900">
                Concierge
              </Link>
              <Link href="/story" className="text-stone-600 hover:text-stone-900">
                Story of Us
              </Link>
              <Link href="/vows" className="text-stone-600 hover:text-stone-900">
                Vows <span className="text-rose-400">🔒</span>
              </Link>
              <span className="hidden rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 ring-1 ring-emerald-200 sm:inline">
                EU-resident · local model
              </span>
            </div>
          </nav>
        </header>
        <main className="mx-auto max-w-5xl px-5 py-8">{children}</main>
        <footer className="mx-auto max-w-5xl px-5 py-10 text-center text-xs text-stone-400">
          Guest &amp; relationship data never leaves local infrastructure.
        </footer>
      </body>
    </html>
  );
}
