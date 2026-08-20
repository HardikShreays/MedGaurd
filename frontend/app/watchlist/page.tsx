"use client";

import { FormEvent, useEffect, useState } from "react";
import { Fail } from "@/components/fail";
import {
  PHARMACIES,
  PHARMACY_LABEL,
  api,
  inr,
  when,
  type AlertRow,
  type Medicine,
  type WatchItem,
} from "@/lib/api";

export default function WatchlistPage() {
  const [medicines, setMedicines] = useState<Medicine[]>([]);
  const [watches, setWatches] = useState<WatchItem[] | null>(null);
  const [alerts, setAlerts] = useState<AlertRow[]>([]);
  const [webhook, setWebhook] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [flash, setFlash] = useState<string | null>(null);

  const [medicineId, setMedicineId] = useState<number | "">("");
  const [pharmacy, setPharmacy] = useState("");
  const [priceBelow, setPriceBelow] = useState("");
  const [restock, setRestock] = useState(true);

  function load() {
    return Promise.all([
      api<{ medicines: Medicine[] }>("/api/medicines"),
      api<{ watchlist: WatchItem[]; webhook: boolean }>("/api/watchlist"),
      api<{ alerts: AlertRow[]; webhook: boolean }>("/api/alerts"),
    ]).then(([meds, w, a]) => {
      setMedicines(meds.medicines);
      setWatches(w.watchlist);
      setWebhook(w.webhook);
      setAlerts(a.alerts);
      if (medicineId === "") {
        const q = Number(new URLSearchParams(window.location.search).get("medicine") || "");
        if (q && meds.medicines.some((m) => m.id === q)) setMedicineId(q);
        else if (meds.medicines[0]) setMedicineId(meds.medicines[0].id);
      }
    });
  }

  useEffect(() => {
    load().catch((e: Error) => setErr(e.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function onAdd(e: FormEvent) {
    e.preventDefault();
    if (medicineId === "") return;
    setBusy(true);
    setFlash(null);
    try {
      await api("/api/watchlist", {
        method: "POST",
        body: JSON.stringify({
          medicine_id: medicineId,
          pharmacy: pharmacy || null,
          price_below: priceBelow === "" ? null : Number(priceBelow),
          notify_restock: restock,
        }),
      });
      await load();
      setFlash("Watch added.");
    } catch (ex) {
      setFlash((ex as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onRemove(id: number) {
    setBusy(true);
    try {
      await api(`/api/watchlist/${id}`, { method: "DELETE" });
      await load();
    } catch (ex) {
      setFlash((ex as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onCheck(force: boolean) {
    setBusy(true);
    setFlash(null);
    try {
      const r = await api<{ fired: number; delivered: boolean; webhook: boolean }>(
        `/api/alerts/check?force=${force ? "1" : "0"}`,
        { method: "POST" },
      );
      await load();
      setFlash(
        r.fired
          ? `${r.fired} alert${r.fired === 1 ? "" : "s"} · ${r.delivered ? "delivered to webhook" : r.webhook ? "webhook failed" : "logged (set DISCORD_WEBHOOK_URL)"}`
          : "No new breaches (same price already alerted — use Force for demo).",
      );
    } catch (ex) {
      setFlash((ex as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onTest() {
    setBusy(true);
    setFlash(null);
    try {
      await api("/api/alerts/test", { method: "POST" });
      await load();
      setFlash("Test ping delivered.");
    } catch (ex) {
      setFlash((ex as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (err) return <Fail msg={err} />;
  if (!watches) return <p className="font-mono text-sm text-mute">loading watchlist…</p>;

  return (
    <div className="space-y-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-heal">Watchlist + alerts</p>
          <h1 className="font-serif text-4xl leading-tight sm:text-5xl">Tell me when it moves.</h1>
          <p className="mt-2 max-w-xl text-sm text-mute">
            Price-below and restock watches persist in SQLite. After every ingest they fire to Discord
            (or Slack) if a webhook is set.
          </p>
        </div>
        <span
          className={`rounded-full px-3 py-1 font-mono text-[11px] uppercase tracking-wider ${
            webhook ? "bg-heal/15 text-heal" : "border border-warn/40 text-warn"
          }`}
        >
          {webhook ? "webhook ready" : "webhook unset"}
        </span>
      </header>

      <form
        onSubmit={onAdd}
        className="grid gap-3 rounded-2xl border border-line bg-panel/80 p-4 sm:grid-cols-2 lg:grid-cols-5"
      >
        <label className="block sm:col-span-2 lg:col-span-1">
          <span className="font-mono text-[10px] uppercase tracking-wider text-mute">Medicine</span>
          <select
            value={medicineId}
            onChange={(e) => setMedicineId(Number(e.target.value))}
            className="mt-1 w-full rounded-xl border border-line bg-panel px-3 py-2.5 outline-none ring-heal/40 focus:ring-2"
          >
            {medicines.map((m) => (
              <option key={m.id} value={m.id}>
                {m.generic_name}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="font-mono text-[10px] uppercase tracking-wider text-mute">Pharmacy</span>
          <select
            value={pharmacy}
            onChange={(e) => setPharmacy(e.target.value)}
            className="mt-1 w-full rounded-xl border border-line bg-panel px-3 py-2.5 outline-none ring-heal/40 focus:ring-2"
          >
            <option value="">any</option>
            {PHARMACIES.map((ph) => (
              <option key={ph} value={ph}>
                {PHARMACY_LABEL[ph]}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="font-mono text-[10px] uppercase tracking-wider text-mute">Price at or below ₹</span>
          <input
            type="number"
            step="0.1"
            min="0"
            value={priceBelow}
            onChange={(e) => setPriceBelow(e.target.value)}
            placeholder="50"
            className="mt-1 w-full rounded-xl border border-line bg-panel px-3 py-2.5 outline-none ring-heal/40 focus:ring-2"
          />
        </label>
        <label className="flex items-end gap-2 pb-2">
          <input
            type="checkbox"
            checked={restock}
            onChange={(e) => setRestock(e.target.checked)}
            className="h-4 w-4 accent-[#5dffb1]"
          />
          <span className="font-mono text-xs uppercase tracking-wider text-mute">notify restock</span>
        </label>
        <button
          type="submit"
          disabled={busy}
          className="rounded-xl bg-heal px-4 py-2.5 font-mono text-xs uppercase tracking-wider text-[#08110e] disabled:opacity-50 lg:self-end"
        >
          Add watch
        </button>
      </form>

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={() => onCheck(false)}
          className="rounded-full border border-line px-3 py-1.5 font-mono text-xs uppercase tracking-wider text-mute hover:text-ink disabled:opacity-50"
        >
          Check now
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => onCheck(true)}
          className="rounded-full border border-line px-3 py-1.5 font-mono text-xs uppercase tracking-wider text-mute hover:text-ink disabled:opacity-50"
        >
          Force check (demo)
        </button>
        <button
          type="button"
          disabled={busy || !webhook}
          onClick={onTest}
          className="rounded-full border border-line px-3 py-1.5 font-mono text-xs uppercase tracking-wider text-mute hover:text-ink disabled:opacity-50"
        >
          Test webhook
        </button>
      </div>
      {flash && <p className="font-mono text-sm text-heal">{flash}</p>}

      <section className="space-y-3">
        <h2 className="font-serif text-2xl">Active watches</h2>
        <div className="space-y-2">
          {watches.map((w) => (
            <article
              key={w.id}
              className="flex flex-col gap-2 rounded-2xl border border-line bg-panel/80 px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
            >
              <div>
                <p className="font-serif text-xl">{w.generic_name || `medicine #${w.medicine_id}`}</p>
                <p className="font-mono text-xs text-mute">
                  {w.pharmacy ? PHARMACY_LABEL[w.pharmacy] ?? w.pharmacy : "any pharmacy"}
                  {w.price_below != null ? ` · ≤ ${inr(w.price_below)}` : ""}
                  {w.notify_restock ? " · restock" : ""}
                </p>
                {w.note && <p className="mt-1 text-sm text-mute">{w.note}</p>}
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={() => onRemove(w.id)}
                className="font-mono text-[11px] uppercase tracking-wider text-crit hover:underline disabled:opacity-50"
              >
                remove
              </button>
            </article>
          ))}
          {!watches.length && <p className="text-mute">No watches yet — add one above.</p>}
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="font-serif text-2xl">Fired alerts</h2>
        <ul className="space-y-2">
          {alerts.map((a) => (
            <li
              key={a.id}
              className="flex flex-col gap-1 rounded-xl border border-line px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
            >
              <p className="text-sm">
                <span className="font-mono text-[11px] uppercase tracking-wider text-mute">{a.kind}</span>{" "}
                {a.detail}
              </p>
              <p className="font-mono text-[11px] uppercase tracking-wider text-mute">
                {a.delivered ? "delivered" : "logged"} · {when(a.created_at)}
              </p>
            </li>
          ))}
          {!alerts.length && <p className="text-mute">None yet. Run ingest or Check now.</p>}
        </ul>
      </section>
    </div>
  );
}
