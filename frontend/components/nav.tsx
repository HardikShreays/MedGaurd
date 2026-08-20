"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Compare" },
  { href: "/health", label: "Health" },
  { href: "/timeline", label: "Timeline" },
  { href: "/history", label: "History" },
  { href: "/watchlist", label: "Watchlist" },
];

export function Nav() {
  const path = usePathname();
  return (
    <header className="sticky top-0 z-20 border-b border-line/80 bg-[#08110e]/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <Link href="/" className="flex items-baseline gap-2">
          <span className="font-serif text-2xl tracking-tight">MedGuard</span>
          <span className="font-mono text-[10px] uppercase tracking-[0.22em] text-mute">
            self-heal
          </span>
        </Link>
        <nav className="flex gap-1 overflow-x-auto">
          {LINKS.map((l) => {
            const on = path === l.href;
            return (
              <Link
                key={l.href}
                href={l.href}
                className={`rounded-full px-3 py-1.5 font-mono text-xs uppercase tracking-wider ${
                  on ? "bg-heal text-[#08110e]" : "text-mute hover:text-ink"
                }`}
              >
                {l.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
