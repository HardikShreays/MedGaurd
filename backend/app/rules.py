"""Guardian rules R1–R5. Each rule is independent and testable."""

from __future__ import annotations

import hashlib
import json
import statistics
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

REQUIRED_KEYS = (
    "medicine_name",
    "generic_name",
    "brand",
    "pharmacy",
    "pack_size",
    "price",
    "mrp",
    "discount_percent",
    "stock_status",
    "manufacturer",
    "product_url",
)

STALE_RUNS = 3  # identical consecutive run hashes → R4
CROSS_PHARMACY_BAND = 0.60  # ±60% from median across pharmacies


@dataclass
class RuleViolation:
    rule_id: str
    record_id: int | None
    severity: str  # high | medium | low
    detail: str
    pharmacy: str | None = None


def _rid(rec: dict) -> int | None:
    v = rec.get("id")
    return int(v) if v is not None else None


def _pharmacy(rec: dict) -> str | None:
    return rec.get("pharmacy")


def r1_schema_completeness(batch: list[dict], **_ctx) -> list[RuleViolation]:
    """Required fields present as keys (null OK, missing key is not)."""
    out: list[RuleViolation] = []
    for rec in batch:
        missing = [k for k in REQUIRED_KEYS if k not in rec]
        if missing:
            out.append(
                RuleViolation(
                    "R1",
                    _rid(rec),
                    "high",
                    f"missing keys: {', '.join(missing)}",
                    _pharmacy(rec),
                )
            )
    return out


def r2_price_sanity(batch: list[dict], history: list[dict] | None = None, **_ctx) -> list[RuleViolation]:
    """price ≤ 0, or outside median±3σ of trailing 7-day history per medicine+pharmacy."""
    out: list[RuleViolation] = []
    history = history or []
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)

    def in_window(h: dict) -> bool:
        raw = h.get("scraped_at")
        if not raw:
            return True
        try:
            ts = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            return ts >= cutoff
        except ValueError:
            return True

    hist_by_key: dict[tuple, list[float]] = {}
    for h in history:
        if not in_window(h):
            continue
        p = h.get("price")
        if not isinstance(p, (int, float)):
            continue
        key = (h.get("medicine_id"), h.get("pharmacy"))
        hist_by_key.setdefault(key, []).append(float(p))

    for rec in batch:
        price = rec.get("price")
        if price is not None and not isinstance(price, (int, float)):
            out.append(
                RuleViolation(
                    "R2",
                    _rid(rec),
                    "high",
                    f"non-numeric price: {price!r}",
                    _pharmacy(rec),
                )
            )
            continue
        if isinstance(price, (int, float)) and price <= 0:
            out.append(
                RuleViolation(
                    "R2",
                    _rid(rec),
                    "high",
                    f"price ≤ 0: {price}",
                    _pharmacy(rec),
                )
            )
            continue
        if not isinstance(price, (int, float)):
            continue
        key = (rec.get("medicine_id"), rec.get("pharmacy"))
        prices = hist_by_key.get(key, [])
        if len(prices) < 2:
            continue
        med = statistics.median(prices)
        try:
            sigma = statistics.stdev(prices)
        except statistics.StatisticsError:
            continue
        if sigma == 0:
            if price != med:
                out.append(
                    RuleViolation(
                        "R2",
                        _rid(rec),
                        "high",
                        f"price {price} ≠ stable history median {med:.2f} (σ=0)",
                        _pharmacy(rec),
                    )
                )
            continue
        lo, hi = med - 3 * sigma, med + 3 * sigma
        if price < lo or price > hi:
            out.append(
                RuleViolation(
                    "R2",
                    _rid(rec),
                    "high",
                    f"price {price} outside [{lo:.2f}, {hi:.2f}] (median={med:.2f}, σ={sigma:.2f})",
                    _pharmacy(rec),
                )
            )
    return out


def r3_stock_logic(batch: list[dict], **_ctx) -> list[RuleViolation]:
    """in_stock + null price; out_of_stock + add-to-cart indicator."""
    out: list[RuleViolation] = []
    for rec in batch:
        stock = rec.get("stock_status")
        price = rec.get("price")
        if stock == "in_stock" and price is None:
            out.append(
                RuleViolation(
                    "R3",
                    _rid(rec),
                    "medium",
                    "in_stock with null price",
                    _pharmacy(rec),
                )
            )
        # optional scraped signal — only when present
        atc = rec.get("add_to_cart")
        if stock == "out_of_stock" and atc in (True, "true", "yes", 1, "1"):
            out.append(
                RuleViolation(
                    "R3",
                    _rid(rec),
                    "medium",
                    "out_of_stock but add_to_cart is live",
                    _pharmacy(rec),
                )
            )
    return out


def batch_hash(batch: list[dict]) -> str:
    """Stable hash of a pharmacy batch for staleness (R4)."""
    rows = []
    for r in batch:
        rows.append(
            {
                "medicine_name": r.get("medicine_name"),
                "pack_size": r.get("pack_size"),
                "price": r.get("price"),
                "stock_status": r.get("stock_status"),
                "product_url": r.get("product_url"),
            }
        )
    rows.sort(key=lambda x: json.dumps(x, sort_keys=True, default=str))
    blob = json.dumps(rows, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()


def r4_staleness(
    batch: list[dict],
    prior_hashes: list[str] | None = None,
    **_ctx,
) -> list[RuleViolation]:
    """N identical consecutive run hashes for this collector → flag."""
    prior_hashes = prior_hashes or []
    if not batch:
        return []
    h = batch_hash(batch)
    pharmacy = _pharmacy(batch[0])
    # need STALE_RUNS-1 prior identical hashes + current = STALE_RUNS identical
    if len(prior_hashes) >= STALE_RUNS - 1 and all(x == h for x in prior_hashes[-(STALE_RUNS - 1) :]):
        return [
            RuleViolation(
                "R4",
                None,
                "high",
                f"{STALE_RUNS} identical consecutive runs (hash={h[:12]}…)",
                pharmacy,
            )
        ]
    return []


def r5_cross_pharmacy(batch: list[dict], **_ctx) -> list[RuleViolation]:
    """Same medicine_id + pack_size: price variance beyond ±band across pharmacies."""
    out: list[RuleViolation] = []
    groups: dict[tuple, list[dict]] = {}
    for rec in batch:
        mid = rec.get("medicine_id")
        if mid is None or not isinstance(rec.get("price"), (int, float)):
            continue
        pack = (rec.get("pack_size") or "").strip().lower() or None
        groups.setdefault((mid, pack), []).append(rec)

    for (mid, pack), recs in groups.items():
        pharmacies = {r.get("pharmacy") for r in recs}
        if len(pharmacies) < 2:
            continue
        prices = [float(r["price"]) for r in recs]
        med = statistics.median(prices)
        if med <= 0:
            continue
        lo, hi = med * (1 - CROSS_PHARMACY_BAND), med * (1 + CROSS_PHARMACY_BAND)
        for r in recs:
            p = float(r["price"])
            if p < lo or p > hi:
                out.append(
                    RuleViolation(
                        "R5",
                        _rid(r),
                        "low",
                        f"medicine_id={mid} pack={pack!r}: price {p} vs cross-pharmacy median {med:.2f} "
                        f"(band ±{int(CROSS_PHARMACY_BAND * 100)}%)",
                        _pharmacy(r),
                    )
                )
    return out


RULES = (
    r1_schema_completeness,
    r2_price_sanity,
    r3_stock_logic,
    r4_staleness,
    r5_cross_pharmacy,
)


def evaluate(
    batch: list[dict],
    *,
    history: list[dict] | None = None,
    prior_hashes_by_pharmacy: dict[str, list[str]] | None = None,
) -> list[RuleViolation]:
    """Run all rules. prior_hashes_by_pharmacy maps pharmacy → oldest→newest hashes (excl. current)."""
    prior_hashes_by_pharmacy = prior_hashes_by_pharmacy or {}
    violations: list[RuleViolation] = []

    # R1–R3, R5 on full batch
    for rule in (r1_schema_completeness, r2_price_sanity, r3_stock_logic, r5_cross_pharmacy):
        violations.extend(rule(batch, history=history or []))

    # R4 per pharmacy
    by_ph: dict[str, list[dict]] = {}
    for rec in batch:
        ph = rec.get("pharmacy") or "unknown"
        by_ph.setdefault(ph, []).append(rec)
    for ph, rows in by_ph.items():
        violations.extend(r4_staleness(rows, prior_hashes=prior_hashes_by_pharmacy.get(ph, [])))

    return violations


def as_dict(v: RuleViolation) -> dict[str, Any]:
    return {
        "rule_id": v.rule_id,
        "record_id": v.record_id,
        "severity": v.severity,
        "detail": v.detail,
        "pharmacy": v.pharmacy,
    }
