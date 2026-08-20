"use client";

import { useEffect, useMemo, useState } from "react";
import { Fail } from "@/components/fail";
import { PHARMACY_LABEL, api, when, type TimelineEvent } from "@/lib/api";

const KINDS = ["all", "run", "violation", "heal"] as const;

export default function TimelinePage() {
  const [events, setEvents] = useState<TimelineEvent[] | null>(null);
  const [kind, setKind] = useState<(typeof KINDS)[number]>("all");
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api<{ events: TimelineEvent[] }>("/api/health/timeline?limit=200")
      .then((d) => setEvents(d.events))
      .catch((e: Error) => setErr(e.message));
  }, []);

  const shown = useMemo(
    () => {
      const list = events ?? [];
      return kind === "all" ? list : list.filter((e) => e.kind === kind);
    },
    [events, kind],
  );
  const proof = (events ?? []).find((e) => e.kind === "heal");

  if (err) return <Fail msg={err} />;
  if (!events) return <p className="font-mono text-sm text-mute">loading timeline…</p>;

  return (
    <div className="space-y-6">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-heal">Healing timeline</p>
          <h1 className="font-serif text-4xl leading-tight sm:text-5xl">Break, catch, mend.</h1>
          <p className="mt-2 max-w-xl text-sm text-mute">
            Chronological feed of ingest runs, Guardian violations, and Scraper Studio heal attempts —
            including the Phase 4 proof cycle.
          </p>
        </div>
        <div className="flex flex-wrap gap-1">
          {KINDS.map((k) => (
            <button
              key={k}
              onClick={() => setKind(k)}
              className={`rounded-full px-3 py-1.5 font-mono text-xs uppercase tracking-wider ${
                kind === k ? "bg-heal text-[#08110e]" : "border border-line text-mute"
              }`}
            >
              {k}
            </button>
          ))}
        </div>
      </header>
      {proof && (
        <aside className="rounded-2xl border border-heal/40 bg-heal/10 p-4">
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-heal">Phase 4 proof</p>
          <p className="mt-1 font-serif text-2xl">
            {proof.triggered_by_rule} → heal {proof.outcome}
          </p>
          <pre className="mt-3 overflow-x-auto font-mono text-[11px] text-ink/80">
            {proof.selector_before && <div>before  {proof.selector_before}</div>}
            {proof.selector_after && <div>after   {proof.selector_after}</div>}
          </pre>
        </aside>
      )}
      <ol className="relative ml-2 space-y-0 border-l border-line pl-6">
        {shown.map((e) => (
          <li key={e.id} className="relative py-4">
            <span
              className={`absolute -left-[31px] top-6 h-3.5 w-3.5 rounded-full border-2 border-[#08110e] ${dot(e)}`}
            />
            <EventCard event={e} />
          </li>
        ))}
        {!shown.length && <li className="py-8 text-mute">No events yet — run ingest / self-heal.</li>}
      </ol>
    </div>
  );
}

function dot(e: TimelineEvent) {
  if (e.kind === "heal") {
    return e.outcome === "failed" ? "bg-crit" : "bg-heal";
  }
  if (e.kind === "violation") {
    return e.severity === "high" ? "bg-crit" : "bg-warn";
  }
  return "bg-mute";
}

function EventCard({ event: e }: { event: TimelineEvent }) {
  if (e.kind === "run") {
    return (
      <article className="rounded-xl border border-line bg-panel/60 px-4 py-3">
        <Meta kind="run" ts={e.ts} />
        <p className="font-serif text-xl">Ingest run</p>
        <p className="font-mono text-xs text-mute">
          {e.run_id?.slice(0, 8)} · {e.source && e.source.length > 48 ? `${e.source.slice(0, 48)}…` : e.source}
          {e.finished_at ? ` · finished ${when(e.finished_at)}` : ""}
        </p>
      </article>
    );
  }
  if (e.kind === "violation") {
    return (
      <article className="rounded-xl border border-warn/30 bg-warn/5 px-4 py-3">
        <Meta kind={`violation ${e.rule_id}`} ts={e.ts} />
        <p className="font-serif text-xl">
          {e.rule_id} · {e.severity}
        </p>
        <p className="text-sm text-ink/90">{e.detail}</p>
        <p className="mt-1 font-mono text-xs text-mute">
          {e.pharmacy ? PHARMACY_LABEL[e.pharmacy] ?? e.pharmacy : "all"} · run {e.run_id}
        </p>
      </article>
    );
  }
  const proof = e.triggered_by_rule === "R2" || e.outcome === "simulated";
  return (
    <article className="rounded-xl border border-heal/40 bg-heal/5 px-4 py-3">
      <Meta kind={`heal ${e.outcome ?? ""}`} ts={e.ts} />
      <p className="font-serif text-xl">
        Self-heal {e.outcome}
        {proof ? " · proof cycle" : ""}
      </p>
      <p className="font-mono text-xs text-mute">
        {e.collector_id} · triggered by {e.triggered_by_rule}
      </p>
      {(e.selector_before || e.selector_after) && (
        <pre className="mt-3 overflow-x-auto rounded-lg bg-[#08110e] p-3 font-mono text-[11px] leading-relaxed text-heal/90">
          {e.selector_before && <div>before  {e.selector_before}</div>}
          {e.selector_after && <div>after   {e.selector_after}</div>}
        </pre>
      )}
    </article>
  );
}

function Meta({ kind, ts }: { kind: string; ts: string | null }) {
  return (
    <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-mute">
      {kind} · {when(ts)}
    </p>
  );
}
