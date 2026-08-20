"""Phase 5 health endpoints + scheduler flags. Run: python tests/test_phase5.py"""

import os
import sys
import tempfile
from pathlib import Path

tmp = Path(tempfile.mkdtemp()) / "phase5.db"
os.environ["DATABASE_URL"] = f"sqlite:///{tmp}"
os.environ["MEDGUARD_SCHEDULE"] = "0"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import get_conn, init
from app.main import health_collectors, health_timeline, list_medicines
from app.scheduler import interval_seconds, schedule_enabled


def test_flags():
    os.environ.pop("MEDGUARD_SCHEDULE_SECONDS", None)
    os.environ["MEDGUARD_SCHEDULE_HOURS"] = "4"
    assert interval_seconds() == 4 * 3600
    os.environ["MEDGUARD_SCHEDULE_SECONDS"] = "2"
    assert interval_seconds() == 2.0
    os.environ.pop("MEDGUARD_SCHEDULE", None)
    assert schedule_enabled()
    os.environ["MEDGUARD_SCHEDULE"] = "0"
    assert not schedule_enabled()


def _seed_rows():
    init()
    with get_conn() as conn:
        if conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0]:
            return
        for i, score in enumerate([100.0, 97.0, 85.0, 70.0, 82.0]):
            rid = f"run-{i}"
            ts = f"2026-08-17T0{i}:00:00+00:00"
            conn.execute(
                "INSERT INTO runs (id, started_at, finished_at, source) VALUES (?,?,?,?)",
                (rid, ts, ts, "test"),
            )
            conn.execute(
                """INSERT INTO health_scores (collector_id, run_id, score, created_at)
                   VALUES ('1mg', ?, ?, ?)""",
                (rid, score, ts),
            )
            if i == 3:
                conn.execute(
                    """INSERT INTO violations
                       (run_id, rule_id, record_id, pharmacy, severity, detail, created_at)
                       VALUES (?, 'R2', 1, '1mg', 'high', 'price ≤ 0', ?)""",
                    (rid, ts),
                )
        conn.execute(
            """INSERT INTO healing_events
               (collector_id, triggered_by_rule, timestamp, selector_before, selector_after, outcome)
               VALUES ('fixture:1mg', 'R2', '2026-08-17T03:01:00+00:00', 'before', 'after', 'simulated')"""
        )


def test_collectors_trend():
    _seed_rows()
    body = health_collectors()
    by_ph = {c["pharmacy"]: c for c in body["collectors"]}
    mg = by_ph["1mg"]
    assert mg["score"] == 82.0
    assert mg["trend"] == [100.0, 97.0, 85.0, 70.0, 82.0]
    assert len(set(mg["trend"])) > 1
    assert by_ph["apollo"]["score"] is None and by_ph["apollo"]["trend"] == []


def test_timeline_order_unique():
    _seed_rows()
    body = health_timeline(limit=50)
    events = body["events"]
    ids = [e["id"] for e in events]
    assert len(ids) == len(set(ids))
    ts = [e["ts"] for e in events]
    assert ts == sorted(ts)
    kinds = {e["kind"] for e in events}
    assert kinds >= {"run", "violation", "heal"}
    assert any(e["kind"] == "violation" and e["rule_id"] == "R2" for e in events)


def test_medicines_catalog():
    init()
    body = list_medicines()
    assert len(body["medicines"]) >= 15
    first = body["medicines"][0]
    assert "generic_name" in first and isinstance(first["brands"], list)


if __name__ == "__main__":
    test_flags()
    test_collectors_trend()
    test_timeline_order_unique()
    test_medicines_catalog()
    print("ok")
