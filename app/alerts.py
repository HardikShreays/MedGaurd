"""Watchlist CRUD + Discord alerts after each ingest.

Usage:
    python -m app.alerts           # check latest run
    python -m app.alerts --test    # ping webhook
"""

from __future__ import annotations

import os
from datetime import datetime, timezone

import requests
from pydantic import BaseModel, model_validator

from .adapters import PHARMACIES
from .db import get_conn

DEMO_NOTE = "demo seed — Glycomet 500 is ~₹39; Check now, or drop the threshold to force a live fire"


class WatchIn(BaseModel):
    medicine_id: int
    pharmacy: str | None = None
    price_below: float | None = None
    notify_restock: bool = False
    note: str | None = None

    @model_validator(mode="after")
    def need_trigger(self):
        ph = (self.pharmacy or "").strip() or None
        if ph and ph not in PHARMACIES:
            raise ValueError(f"unknown pharmacy {ph}")
        self.pharmacy = ph
        if self.price_below is None and not self.notify_restock:
            raise ValueError("set price_below and/or notify_restock")
        return self


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def webhook_url() -> str | None:
    return os.getenv("DISCORD_WEBHOOK_URL") or os.getenv("SLACK_WEBHOOK_URL") or None


def webhook_configured() -> bool:
    return bool(webhook_url())


def seed_demo_watchlist(conn) -> None:
    if conn.execute("SELECT COUNT(*) FROM watchlist").fetchone()[0]:
        return
    med = conn.execute(
        "SELECT id FROM medicines WHERE generic_name = ?", ("Metformin 500mg",)
    ).fetchone()
    if not med:
        return
    conn.execute(
        """INSERT INTO watchlist
           (medicine_id, pharmacy, price_below, notify_restock, active, note, created_at)
           VALUES (?, NULL, 50.0, 1, 1, ?, ?)""",
        (med["id"], DEMO_NOTE, _now()),
    )


def _watch_row(row, generics: dict[int, str]) -> dict:
    d = dict(row)
    d["notify_restock"] = bool(d["notify_restock"])
    d["active"] = bool(d["active"])
    d["generic_name"] = generics.get(d["medicine_id"])
    return d


def _generics(conn) -> dict[int, str]:
    return {r["id"]: r["generic_name"] for r in conn.execute("SELECT id, generic_name FROM medicines")}


def list_watches(*, active_only: bool = True) -> dict:
    with get_conn() as conn:
        q = "SELECT * FROM watchlist"
        if active_only:
            q += " WHERE active = 1"
        q += " ORDER BY id"
        gens = _generics(conn)
        return {
            "watchlist": [_watch_row(r, gens) for r in conn.execute(q)],
            "webhook": webhook_configured(),
        }


def add_watch(body: WatchIn) -> dict:
    with get_conn() as conn:
        med = conn.execute("SELECT id FROM medicines WHERE id = ?", (body.medicine_id,)).fetchone()
        if not med:
            raise ValueError(f"medicine {body.medicine_id} not found")
        cur = conn.execute(
            """INSERT INTO watchlist
               (medicine_id, pharmacy, price_below, notify_restock, active, note, created_at)
               VALUES (?, ?, ?, ?, 1, ?, ?)""",
            (
                body.medicine_id,
                body.pharmacy,
                body.price_below,
                int(body.notify_restock),
                body.note,
                _now(),
            ),
        )
        row = conn.execute("SELECT * FROM watchlist WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _watch_row(row, _generics(conn))


def deactivate_watch(watch_id: int) -> dict:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM watchlist WHERE id = ?", (watch_id,)).fetchone()
        if not row:
            raise ValueError(f"watch {watch_id} not found")
        conn.execute("UPDATE watchlist SET active = 0 WHERE id = ?", (watch_id,))
        return {"ok": True, "id": watch_id}


def list_alerts(limit: int = 50) -> dict:
    cap = min(max(limit, 1), 200)
    with get_conn() as conn:
        gens = _generics(conn)
        rows = conn.execute(
            "SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (cap,)
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["delivered"] = bool(d["delivered"])
            d["generic_name"] = gens.get(d["medicine_id"])
            out.append(d)
        return {"alerts": out, "webhook": webhook_configured()}


def _already_same_price(conn, watch_id: int, pharmacy: str, kind: str, price: float | None) -> bool:
    prev = conn.execute(
        """SELECT price FROM alerts
           WHERE watchlist_id = ? AND pharmacy = ? AND kind = ?
           ORDER BY id DESC LIMIT 1""",
        (watch_id, pharmacy, kind),
    ).fetchone()
    if not prev:
        return False
    if price is None:
        return prev["price"] is None
    return prev["price"] is not None and float(prev["price"]) == float(price)


def _prev_stock(conn, run_id: str, medicine_id: int, pharmacy: str) -> str | None:
    prev = conn.execute(
        """SELECT rec.stock_status
           FROM records rec
           JOIN runs r ON r.id = rec.run_id
           WHERE rec.run_id != ? AND rec.medicine_id = ? AND rec.pharmacy = ?
           ORDER BY r.started_at DESC LIMIT 1""",
        (run_id, medicine_id, pharmacy),
    ).fetchone()
    return prev["stock_status"] if prev else None


def _insert_alert(conn, *, watch_id, run_id, medicine_id, pharmacy, kind, price, detail) -> dict:
    cur = conn.execute(
        """INSERT INTO alerts
           (watchlist_id, run_id, medicine_id, pharmacy, kind, price, detail, delivered, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)""",
        (watch_id, run_id, medicine_id, pharmacy, kind, price, detail, _now()),
    )
    return dict(conn.execute("SELECT * FROM alerts WHERE id = ?", (cur.lastrowid,)).fetchone())


def deliver(text: str) -> bool:
    url = webhook_url()
    if not url:
        return False
    # Discord: {content}; Slack incoming webhook: {text}
    payload = {"content": text[:2000], "text": text[:2000], "username": "MedGuard"}
    r = requests.post(url, json=payload, timeout=15)
    r.raise_for_status()
    return True


def check_alerts(run_id: str, *, force: bool = False) -> dict:
    fired: list[dict] = []
    with get_conn() as conn:
        watches = conn.execute("SELECT * FROM watchlist WHERE active = 1").fetchall()
        records = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM records WHERE run_id = ? AND unmatched = 0 AND medicine_id IS NOT NULL",
                (run_id,),
            )
        ]
        gens = _generics(conn)
        for w in watches:
            rows = [r for r in records if r["medicine_id"] == w["medicine_id"]]
            if w["pharmacy"]:
                rows = [r for r in rows if r["pharmacy"] == w["pharmacy"]]
            for r in rows:
                name = gens.get(w["medicine_id"]) or r.get("medicine_name") or f"#{w['medicine_id']}"
                ph = r["pharmacy"]
                if w["price_below"] is not None and r.get("price") is not None:
                    if r["price"] <= w["price_below"] and r.get("stock_status") == "in_stock":
                        if force or not _already_same_price(conn, w["id"], ph, "price", r["price"]):
                            fired.append(
                                _insert_alert(
                                    conn,
                                    watch_id=w["id"],
                                    run_id=run_id,
                                    medicine_id=w["medicine_id"],
                                    pharmacy=ph,
                                    kind="price",
                                    price=r["price"],
                                    detail=f"{name} @ {ph}: ₹{r['price']} ≤ ₹{w['price_below']}",
                                )
                            )
                if w["notify_restock"] and r.get("stock_status") == "in_stock":
                    prev = _prev_stock(conn, run_id, w["medicine_id"], ph)
                    if prev == "out_of_stock":
                        if force or not _already_same_price(conn, w["id"], ph, "restock", r.get("price")):
                            fired.append(
                                _insert_alert(
                                    conn,
                                    watch_id=w["id"],
                                    run_id=run_id,
                                    medicine_id=w["medicine_id"],
                                    pharmacy=ph,
                                    kind="restock",
                                    price=r.get("price"),
                                    detail=f"{name} @ {ph}: back in stock" + (f" ₹{r['price']}" if r.get("price") is not None else ""),
                                )
                            )

        delivered = False
        if fired:
            lines = "\n".join(f"• {a['detail']}" for a in fired)
            msg = f"MedGuard alert ({len(fired)})\n{lines}"
            try:
                delivered = deliver(msg)
            except Exception as e:
                print(f"alerts: webhook failed: {e}")
            if delivered:
                ids = [a["id"] for a in fired]
                conn.execute(
                    f"UPDATE alerts SET delivered = 1 WHERE id IN ({','.join('?' * len(ids))})",
                    ids,
                )
                for a in fired:
                    a["delivered"] = 1

    return {
        "run_id": run_id,
        "fired": len(fired),
        "delivered": delivered if fired else False,
        "webhook": webhook_configured(),
        "alerts": fired,
    }


def check_latest(*, force: bool = False) -> dict:
    with get_conn() as conn:
        run = conn.execute("SELECT id FROM runs ORDER BY started_at DESC LIMIT 1").fetchone()
    if not run:
        return {"run_id": None, "fired": 0, "delivered": False, "webhook": webhook_configured(), "alerts": []}
    return check_alerts(run["id"], force=force)


def test_webhook() -> dict:
    ok = False
    err = None
    try:
        ok = deliver("MedGuard test ping — watchlist alerts are wired.")
    except Exception as e:
        err = str(e)
    row = None
    if ok:
        with get_conn() as conn:
            cur = conn.execute(
                """INSERT INTO alerts
                   (watchlist_id, run_id, medicine_id, pharmacy, kind, price, detail, delivered, created_at)
                   VALUES (NULL, NULL, NULL, NULL, 'test', NULL, 'webhook test ping', 1, ?)""",
                (_now(),),
            )
            row = dict(conn.execute("SELECT * FROM alerts WHERE id = ?", (cur.lastrowid,)).fetchone())
    return {"delivered": ok, "webhook": webhook_configured(), "error": err, "alert": row}


def main() -> None:
    import argparse

    from .db import init

    p = argparse.ArgumentParser()
    p.add_argument("--test", action="store_true", help="ping Discord/Slack webhook")
    p.add_argument("--force", action="store_true", help="re-fire even if last alert was the same price")
    args = p.parse_args()
    init()
    if args.test:
        print(test_webhook())
        return
    print(check_latest(force=args.force))


if __name__ == "__main__":
    main()
