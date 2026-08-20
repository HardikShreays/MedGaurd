"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Fail } from "@/components/fail";
import {
  PHARMACIES,
  PHARMACY_LABEL,
  api,
  inr,
  type Medicine,
  type RecordRow,
} from "@/lib/api";

type Group = {
  key: string;
  medicine_id: number | null;
  generic_name: string;
  brands: Set<string>;
  pack: string;
  catalogBrands: string[];
  rows: RecordRow[];
};

export default function ComparePage() {
  const [q, setQ] = useState("");
  const [records, setRecords] = useState<RecordRow[] | null>(null);
  const [medicines, setMedicines] = useState<Medicine[]>([]);
  const [runAt, setRunAt] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api<{ run: { started_at: string } | null; records: RecordRow[] }>("/api/records/latest"),
      api<{ medicines: Medicine[] }>("/api/medicines"),
    ])
      .then(([latest, meds]) => {
        setRecords(latest.records);
        setRunAt(latest.run?.started_at ?? null);
        setMedicines(meds.medicines);
      })
      .catch((e: Error) => setErr(e.message));
  }, []);

  const catalog = useMemo(() => new Map(medicines.map((m) => [m.id, m])), [medicines]);

  const groups = useMemo(() => {
    const map = new Map<string, Group>();
    for (const r of records ?? []) {
      const key = r.medicine_id != null ? `m:${r.medicine_id}` : `u:${r.medicine_name}`;
      let g = map.get(key);
      if (!g) {
        const cat = r.medicine_id != null ? catalog.get(r.medicine_id) : undefined;
        g = {
          key,
          medicine_id: r.medicine_id,
          generic_name: cat?.generic_name || r.generic_name || r.medicine_name || "Unknown",
          brands: new Set(),
          pack: r.pack_size || "",
          catalogBrands: cat?.brands ?? [],
          rows: [],
        };
        map.set(key, g);
      }
      if (r.brand) g.brands.add(r.brand);
      if (!g.pack && r.pack_size) g.pack = r.pack_size;
      g.rows.push(r);
    }
    return [...map.values()].sort((a, b) => a.generic_name.localeCompare(b.generic_name));
  }, [records, catalog]);

  const filtered = groups.filter((g) => {
    const hay = `${g.generic_name} ${[...g.brands].join(" ")} ${g.catalogBrands.join(" ")}`.toLowerCase();
    return hay.includes(q.trim().toLowerCase());
  });

  if (err) return <Fail msg={err} />;
  if (records == null) return <p className="font-mono text-sm text-mute">loading live prices…</p>;

  return (
    <div className="space-y-6">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-heal">Search + compare</p>
          <h1 className="font-serif text-4xl leading-tight sm:text-5xl">What does it cost today?</h1>
          <p className="mt-2 max-w-xl text-sm text-mute">
            Live scrape across four pharmacies. Cheapest in-stock price is marked. Brand mix vs catalog
            generics is called out when they diverge.
          </p>
        </div>
        <label className="block w-full sm:max-w-xs">
          <span className="sr-only">Search medicines</span>
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Metformin, Thyronorm…"
            className="w-full rounded-xl border border-line bg-panel px-3 py-2.5 outline-none ring-heal/40 placeholder:text-mute/70 focus:ring-2"
          />
        </label>
      </header>
      <p className="font-mono text-xs text-mute">
        {filtered.length} medicines · last run {runAt ? new Date(runAt).toLocaleString("en-IN") : "—"}
      </p>
      <div className="space-y-4">
        {filtered.map((g) => (
          <MedicineCard key={g.key} group={g} />
        ))}
        {!filtered.length && records.length > 0 && (
          <p className="text-mute">No medicines match that search.</p>
        )}
      </div>
    </div>
  );
}

function MedicineCard({ group }: { group: Group }) {
  const byPh = new Map(group.rows.map((r) => [r.pharmacy, r]));
  const priced = group.rows.filter((r) => r.stock_status === "in_stock" && r.price != null && r.price > 0);
  const cheapest = priced.length ? Math.min(...priced.map((r) => r.price as number)) : null;
  const dearest = priced.length ? Math.max(...priced.map((r) => r.price as number)) : null;
  const spread =
    cheapest != null && dearest != null && cheapest > 0
      ? Math.round(((dearest - cheapest) / cheapest) * 100)
      : null;
  const listed = [...group.brands];
  const brandMix = listed.length > 1;
  const catalogOnly = group.catalogBrands.filter(
    (b) => !listed.some((l) => l.toLowerCase() === b.toLowerCase()),
  );

  return (
    <article className="overflow-hidden rounded-2xl border border-line bg-panel/80">
      <div className="flex flex-col gap-2 border-b border-line px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="font-serif text-2xl">{group.generic_name}</h2>
          <p className="text-sm text-mute">
            {group.pack || "pack n/a"}
            {listed.length ? ` · listed as ${listed.join(", ")}` : ""}
            {group.medicine_id != null && (
              <>
                {" · "}
                <Link href={`/watchlist?medicine=${group.medicine_id}`} className="text-heal hover:underline">
                  watch
                </Link>
              </>
            )}
          </p>
        </div>
        <div className="flex flex-wrap gap-2 font-mono text-[11px] uppercase tracking-wider">
          {cheapest != null && (
            <span className="rounded-full bg-heal/15 px-2 py-1 text-heal">lowest {inr(cheapest)}</span>
          )}
          {spread != null && spread > 0 && (
            <span className="rounded-full border border-line px-2 py-1 text-mute">
              pharmacy gap {spread}%
            </span>
          )}
          {brandMix ? (
            <span className="rounded-full border border-warn/40 px-2 py-1 text-warn">brand mix</span>
          ) : listed[0] ? (
            <span className="rounded-full border border-line px-2 py-1 text-mute">branded {listed[0]}</span>
          ) : null}
          {catalogOnly.length > 0 && (
            <span className="rounded-full border border-line px-2 py-1 text-mute">
              other brands {catalogOnly.join(", ")}
            </span>
          )}
        </div>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4">
        {PHARMACIES.map((ph) => {
          const r = byPh.get(ph);
          const win = r && cheapest != null && r.price === cheapest && r.stock_status === "in_stock";
          return (
            <div
              key={ph}
              className={`border-t border-line px-4 py-4 sm:border-t-0 md:border-l ${
                win ? "bg-heal/10" : ""
              } first:md:border-l-0`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] uppercase tracking-wider text-mute">
                  {PHARMACY_LABEL[ph]}
                </span>
                {win && <span className="font-mono text-[10px] uppercase text-heal">lowest</span>}
              </div>
              {!r ? (
                <p className="mt-2 text-mute">not in this run</p>
              ) : (
                <>
                  <p className="mt-1 font-serif text-3xl">{inr(r.price)}</p>
                  <p className="text-xs text-mute">
                    MRP {inr(r.mrp)}
                    {r.discount_percent != null ? ` · ${r.discount_percent}% off` : ""}
                  </p>
                  <Stock status={r.stock_status} />
                  {r.product_url && (
                    <a
                      href={r.product_url}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-2 inline-block font-mono text-[11px] text-heal underline-offset-2 hover:underline"
                    >
                      open listing
                    </a>
                  )}
                </>
              )}
            </div>
          );
        })}
      </div>
    </article>
  );
}

function Stock({ status }: { status: RecordRow["stock_status"] }) {
  const map = {
    in_stock: "text-heal",
    out_of_stock: "text-crit",
    unknown: "text-mute",
  };
  const label = { in_stock: "in stock", out_of_stock: "out of stock", unknown: "stock unknown" };
  return (
    <p className={`mt-1 font-mono text-xs uppercase tracking-wider ${map[status]}`}>{label[status]}</p>
  );
}
