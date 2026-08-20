"use client";

import { useEffect, useState } from "react";
import { Fail } from "@/components/fail";
import { Sparkline } from "@/components/sparkline";
import {
  PHARMACY_COLOR,
  PHARMACY_LABEL,
  api,
  scoreTone,
  when,
  type CollectorHealth,
} from "@/lib/api";

export default function HealthPage() {
  const [collectors, setCollectors] = useState<CollectorHealth[] | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api<{ collectors: CollectorHealth[] }>("/api/health/collectors")
      .then((d) => setCollectors(d.collectors))
      .catch((e: Error) => setErr(e.message));
  }, []);

  if (err) return <Fail msg={err} />;
  if (!collectors) return <p className="font-mono text-sm text-mute">loading collector health…</p>;

  return (
    <div className="space-y-6">
      <header>
        <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-heal">Collector health</p>
        <h1 className="font-serif text-4xl leading-tight sm:text-5xl">How the scrapers are holding.</h1>
        <p className="mt-2 max-w-xl text-sm text-mute">
          Weighted Guardian score per pharmacy (0–100). Sparkline is the last five runs, oldest first.
        </p>
      </header>
      <div className="grid gap-4 sm:grid-cols-2">
        {(collectors).map((c) => {
          const tone = scoreTone(c.score);
          const color = tone === "heal" ? "#5dffb1" : tone === "warn" ? "#f0c36a" : "#ff7a6e";
          return (
            <article key={c.pharmacy} className="rounded-2xl border border-line bg-panel/80 p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-mute">
                    {PHARMACY_LABEL[c.pharmacy] ?? c.pharmacy}
                  </p>
                  {c.collector_id && c.collector_id !== c.pharmacy && (
                    <p className="mt-1 font-mono text-[10px] text-mute/80">{c.collector_id}</p>
                  )}
                </div>
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ background: PHARMACY_COLOR[c.pharmacy] ?? color }}
                />
              </div>
              <p className="mt-4 font-serif text-6xl tabular-nums" style={{ color }}>
                {c.score == null ? "—" : Math.round(c.score)}
              </p>
              <p className="font-mono text-xs uppercase tracking-wider text-mute">
                scored {when(c.scored_at)}
              </p>
              <div className="mt-4">
                <Sparkline values={c.trend} color={color} />
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
