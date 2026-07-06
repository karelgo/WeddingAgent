import type { Metadata, Viewport } from "next";
import Link from "next/link";
import "./globals.css";
import BottomNav from "./_components/BottomNav";
import ServiceWorker from "./_components/ServiceWorker";

export const viewport: Viewport = {
  themeColor: "#e11d48",
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export const metadata: Metadata = {
  title: "Vow Atelier",
  description: "An agentic studio for writing wedding vows that sound like you — private, grounded in your own memories, never sent to the cloud.",
  applicationName: "Vow Atelier",
  appleWebApp: { capable: true, statusBarStyle: "default", title: "Vows" },
  formatDetection: { telephone: false },
};

const NAV = [
  { href: "/", label: "Home" },
  { href: "/interview", label: "Interview" },
  { href: "/write", label: "Write" },
  { href: "/inspire", label: "Inspire" },
  { href: "/deliver", label: "Deliver" },
  { href: "/balance", label: "Balance" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header
          className="sticky top-0 z-20 border-b border-stone-200 bg-white/80 backdrop-blur"
          style={{ paddingTop: "env(safe-area-inset-top)" }}
        >
          <nav className="mx-auto flex max-w-5xl items-center justify-between gap-3 px-5 py-3">
            <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight text-stone-800">
              <span aria-hidden className="text-rose-500">❦</span>
              Vow&nbsp;Atelier
            </Link>
            <div className="hidden items-center gap-5 text-sm md:flex">
              {NAV.map((n) => (
                <Link key={n.href} href={n.href} className="text-stone-600 hover:text-stone-900">
                  {n.label}
                </Link>
              ))}
            </div>
            <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 ring-1 ring-emerald-200">
              private&nbsp;· local
            </span>
          </nav>
        </header>

        <main className="mx-auto max-w-5xl px-5 py-6 pb-24 md:py-8 md:pb-10">{children}</main>

        <footer className="mx-auto hidden max-w-5xl px-5 py-10 text-center text-xs text-stone-400 md:block">
          Your memories, drafts, and vows never leave your own infrastructure.
        </footer>

        <BottomNav />
        <ServiceWorker />
      </body>
    </html>
  );
}
