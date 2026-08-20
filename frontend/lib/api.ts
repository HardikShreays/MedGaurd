export const PHARMACIES = ["1mg", "pharmeasy", "netmeds", "apollo"] as const;
export type Pharmacy = (typeof PHARMACIES)[number];

export const PHARMACY_LABEL: Record<string, string> = {
  "1mg": "1mg",
  pharmeasy: "PharmEasy",
  netmeds: "Netmeds",
  apollo: "Apollo",
};

export const PHARMACY_COLOR: Record<string, string> = {
  "1mg": "#5dffb1",
  pharmeasy: "#7eb8ff",
  netmeds: "#e0a6ff",
  apollo: "#ffc07e",
};

export type Stock = "in_stock" | "out_of_stock" | "unknown";

export type RecordRow = {
  id?: number;
  medicine_name: string | null;
  generic_name: string | null;
  brand: string | null;
  pharmacy: string;
  pack_size: string | null;
  price: number | null;
  mrp: number | null;
  discount_percent: number | null;
  stock_status: Stock;
  manufacturer: string | null;
  product_url: string | null;
  scraped_at: string;
  run_id: string;
  medicine_id: number | null;
  unmatched: boolean;
};

export type Medicine = {
  id: number;
  generic_name: string;
  brands: string[];
  category: string | null;
};

export type TimelineEvent = {
  id: string;
  kind: "run" | "violation" | "heal";
  ts: string | null;
  run_id?: string;
  source?: string;
  finished_at?: string | null;
  rule_id?: string;
  record_id?: number | null;
  pharmacy?: string | null;
  severity?: string;
  detail?: string;
  collector_id?: string | null;
  triggered_by_rule?: string | null;
  outcome?: string | null;
  selector_before?: string | null;
  selector_after?: string | null;
};

export type CollectorHealth = {
  pharmacy: string;
  collector_id: string;
  score: number | null;
  scored_at: string | null;
  trend: number[];
  run_ids: string[];
};

export type WatchItem = {
  id: number;
  medicine_id: number;
  generic_name?: string | null;
  pharmacy: string | null;
  price_below: number | null;
  notify_restock: boolean;
  active: boolean;
  note: string | null;
  created_at: string;
};

export type AlertRow = {
  id: number;
  watchlist_id: number | null;
  run_id: string | null;
  medicine_id: number | null;
  generic_name?: string | null;
  pharmacy: string | null;
  kind: string;
  price: number | null;
  detail: string;
  delivered: boolean;
  created_at: string;
};

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, {
    ...init,
    headers: {
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });
  if (!r.ok) {
    let extra = "";
    try {
      const body = await r.json();
      extra = body.detail ? `: ${typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail)}` : "";
    } catch {
      extra = "";
    }
    throw new Error(`${path} ${r.status}${extra}`);
  }
  return r.json();
}

export function inr(n: number | null | undefined) {
  if (n == null || Number.isNaN(n)) return "—";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 1,
  }).format(n);
}

export function when(ts: string | null | undefined) {
  if (!ts) return "—";
  const d = new Date(ts);
  if (Number.isNaN(d.getTime())) return ts;
  return d.toLocaleString("en-IN", { hour12: false });
}

export function scoreTone(score: number | null) {
  if (score == null) return "mute";
  if (score >= 90) return "heal";
  if (score >= 70) return "warn";
  return "crit";
}
