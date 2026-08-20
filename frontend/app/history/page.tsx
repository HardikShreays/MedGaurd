"use client";

import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Fail } from "@/components/fail";
import {
  PHARMACIES,
  PHARMACY_COLOR,
  PHARMACY_LABEL,
  api,
  inr,
  type Medicine,
  type RecordRow,
} from "@/lib/api";

export default function HistoryPage() {
  const [medicines, setMedicines] = useState<Medicine[]>([]);
  const [id, setId] = useState<number | "">("");
  const [records, setRecords] = useState<RecordRow[]>([]);
  const [label, setLabel] = useState("");
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api<{ medicines: Medicine[] }>("/api/medicines")
      .then((d) => {
        setMedicines(d.medicines);
        if (d.medicines[0]) setId(d.medicines[0].id);
      })
      .catch((e: Error) => setErr(e.message));
  }, []);

  useEffect(() => {
    if (id === "") return;
    api<{ medicine: Medicine; records: RecordRow[] }>(`/api/medicines/${id}/history`)
      .then((d) => {
        setRecords(d.records);
        setLabel(d.medicine.generic_name);
      })
      .catch((e: Error) => setErr(e.message));
  }, [id]);

  const data = useMemo(() => {
    const byTs = new Map<string, Record<string, number | string>>();
    for (const r of records) {
      const ts = r.scraped_at;
      const row = byTs.get(ts) ?? { ts };
      if (r.price != null) row[r.pharmacy] = r.price;
      byTs.set(ts, row);
    }
    return [...byTs.values()].sort((a, b) => String(a.ts).localeCompare(String(b.ts)));
  }, [records]);

  if (err) return <Fail msg={err} />;

  return (
    <div className="space-y-6">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-heal">Price history</p>
          <h1 className="font-serif text-4xl leading-tight sm:text-5xl">{label || "Pick a medicine"}</h1>
          <p className="mt-2 max-w-xl text-sm text-mute">
            One line per pharmacy from every ingest. Seeded Phase 5 runs give the trend its shape.
          </p>
        </div>
        <label className="block w-full sm:max-w-xs">
          <span className="sr-only">Medicine</span>
          <select
            value={id}
            onChange={(e) => setId(Number(e.target.value))}
            className="w-full rounded-xl border border-line bg-panel px-3 py-2.5 outline-none ring-heal/40 focus:ring-2"
          >
            {medicines.map((m) => (
              <option key={m.id} value={m.id}>
                {m.generic_name}
              </option>
            ))}
          </select>
        </label>
      </header>
      <div className="h-[420px] rounded-2xl border border-line bg-panel/80 p-3 sm:p-4">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid stroke="#1c332c" strokeDasharray="3 3" />
            <XAxis
              dataKey="ts"
              tickFormatter={(v) => new Date(v).toLocaleDateString("en-IN", { month: "short", day: "numeric" })}
              stroke="#7d9a8c"
              tick={{ fontSize: 11, fontFamily: "IBM Plex Mono, monospace" }}
            />
            <YAxis
              stroke="#7d9a8c"
              tick={{ fontSize: 11, fontFamily: "IBM Plex Mono, monospace" }}
              tickFormatter={(v) => `₹${v}`}
            />
            <Tooltip
              contentStyle={{ background: "#0f1a16", border: "1px solid #1c332c", borderRadius: 12 }}
              labelFormatter={(v) => new Date(String(v)).toLocaleString("en-IN")}
              formatter={(v, name) => [inr(Number(v)), PHARMACY_LABEL[String(name)] ?? name]}
            />
            <Legend formatter={(n) => PHARMACY_LABEL[n] ?? n} />
            {PHARMACIES.map((ph) => (
              <Line
                key={ph}
                type="monotone"
                dataKey={ph}
                stroke={PHARMACY_COLOR[ph]}
                dot={false}
                strokeWidth={2}
                connectNulls
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
