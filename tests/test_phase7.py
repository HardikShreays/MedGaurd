"""Phase 7 watchlist + alerts. Run: python tests/test_phase7.py"""

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

tmp = Path(tempfile.mkdtemp()) / "phase7.db"
os.environ["DATABASE_URL"] = f"sqlite:///{tmp}"
os.environ["MEDGUARD_SCHEDULE"] = "0"
os.environ.pop("DISCORD_WEBHOOK_URL", None)
os.environ.pop("SLACK_WEBHOOK_URL", None)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.alerts import WatchIn, add_watch, check_alerts, list_watches
from app.db import db_path, get_conn, init

os.environ.pop("DISCORD_WEBHOOK_URL", None)
os.environ.pop("SLACK_WEBHOOK_URL", None)


def _run(run_id: str, rows: list[dict], started: str = "2026-08-20T00:00:00+00:00"):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO runs (id, started_at, finished_at, source) VALUES (?,?,?,?)",
            (run_id, started, started, "test"),
        )
        for r in rows:
            conn.execute(
                """INSERT INTO records (
                    run_id, medicine_id, unmatched, pharmacy, medicine_name, generic_name,
                    brand, pack_size, price, mrp, discount_percent, stock_status,
                    manufacturer, product_url, scraped_at
                ) VALUES (?,?,0,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    run_id,
                    r["medicine_id"],
                    r["pharmacy"],
                    "Glycomet",
                    "Metformin",
                    "Glycomet",
                    "20 tablets",
                    r.get("price"),
                    45.0,
                    10.0,
                    r["stock_status"],
                    "USV",
                    "https://example.com",
                    started,
                ),
            )


def test_seed_and_persist():
    init()
    first = list_watches()
    assert len(first["watchlist"]) == 1
    assert first["watchlist"][0]["price_below"] == 50.0
    assert first["watchlist"][0]["notify_restock"] is True
    path = db_path()
    assert path.exists()
    init()  # second process-style reopen
    again = list_watches()
    assert again["watchlist"][0]["id"] == first["watchlist"][0]["id"]
    assert again["watchlist"][0]["medicine_id"] == first["watchlist"][0]["medicine_id"]


def test_price_alert_fires_once_then_dedupes():
    init()
    w = list_watches()["watchlist"][0]
    _run("run-a", [{"medicine_id": w["medicine_id"], "pharmacy": "1mg", "price": 38.7, "stock_status": "in_stock"}])
    with patch("app.alerts.requests.post") as post:
        os.environ["DISCORD_WEBHOOK_URL"] = "https://example.com/hook"
        post.return_value.raise_for_status = lambda: None
        a = check_alerts("run-a")
        assert a["fired"] == 1
        assert a["delivered"] is True
        assert post.call_count == 1
        b = check_alerts("run-a")
        assert b["fired"] == 0
        assert post.call_count == 1
    os.environ.pop("DISCORD_WEBHOOK_URL", None)
    with get_conn() as conn:
        n = conn.execute("SELECT COUNT(*) FROM alerts WHERE kind = 'price'").fetchone()[0]
        delivered = conn.execute("SELECT delivered FROM alerts WHERE kind = 'price'").fetchone()[0]
    assert n == 1 and delivered == 1


def test_no_fire_when_price_above_threshold():
    init()
    w = add_watch(
        WatchIn(medicine_id=list_watches()["watchlist"][0]["medicine_id"], price_below=10.0, pharmacy="apollo")
    )
    _run(
        "run-hi",
        [{"medicine_id": w["medicine_id"], "pharmacy": "apollo", "price": 38.7, "stock_status": "in_stock"}],
        "2026-08-20T01:00:00+00:00",
    )
    out = check_alerts("run-hi")
    assert all(a["watchlist_id"] != w["id"] for a in out["alerts"])


def test_restock_fires_on_out_to_in():
    init()
    med_id = list_watches()["watchlist"][0]["medicine_id"]
    w = add_watch(WatchIn(medicine_id=med_id, notify_restock=True, pharmacy="netmeds"))
    _run(
        "run-out",
        [{"medicine_id": med_id, "pharmacy": "netmeds", "price": None, "stock_status": "out_of_stock"}],
        "2026-08-20T02:00:00+00:00",
    )
    _run(
        "run-in",
        [{"medicine_id": med_id, "pharmacy": "netmeds", "price": 40.0, "stock_status": "in_stock"}],
        "2026-08-20T03:00:00+00:00",
    )
    out = check_alerts("run-in")
    kinds = {a["kind"] for a in out["alerts"] if a["watchlist_id"] == w["id"]}
    assert "restock" in kinds


if __name__ == "__main__":
    test_seed_and_persist()
    test_price_alert_fires_once_then_dedupes()
    test_no_fire_when_price_above_threshold()
    test_restock_fires_on_out_to_in()
    print("ok")
