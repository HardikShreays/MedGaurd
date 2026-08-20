import asyncio
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .adapters import PHARMACIES
from .alerts import (
    WatchIn,
    add_watch,
    check_latest,
    deactivate_watch,
    list_alerts,
    list_watches,
    test_webhook,
)
from .db import get_conn, init
from .ingest import collector_ids
from .models import MedicineRecord
from .scheduler import schedule_enabled, schedule_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    init()
    task = asyncio.create_task(schedule_loop()) if schedule_enabled() else None
    yield
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="MedGuard", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _record(row) -> dict:
    raw = dict(row)
    rec = MedicineRecord.model_validate(raw).model_dump(mode="json")
    rec["id"] = raw.get("id")
    return rec


@app.get("/api/medicines")
def list_medicines():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM medicines ORDER BY generic_name").fetchall()
        medicines = []
        for r in rows:
            d = dict(r)
            raw = d.get("brands") or "[]"
            d["brands"] = json.loads(raw) if isinstance(raw, str) else raw
            medicines.append(d)
        return {"medicines": medicines}


@app.get("/api/records/latest")
def latest_records():
    with get_conn() as conn:
        run = conn.execute("SELECT * FROM runs ORDER BY started_at DESC LIMIT 1").fetchone()
        if not run:
            return {"run": None, "records": []}
        rows = conn.execute(
            "SELECT * FROM records WHERE run_id = ? ORDER BY pharmacy, id",
            (run["id"],),
        ).fetchall()
        recs = [_record(r) for r in rows]
        matched = sum(1 for r in recs if not r["unmatched"])
        return {
            "run": dict(run),
            "record_count": len(recs),
            "matched": matched,
            "unmatched": len(recs) - matched,
            "records": recs,
        }


@app.get("/api/medicines/{medicine_id}/history")
def medicine_history(medicine_id: int):
    with get_conn() as conn:
        med = conn.execute("SELECT * FROM medicines WHERE id = ?", (medicine_id,)).fetchone()
        if not med:
            raise HTTPException(404, f"medicine {medicine_id} not found")
        rows = conn.execute(
            "SELECT * FROM records WHERE medicine_id = ? ORDER BY scraped_at",
            (medicine_id,),
        ).fetchall()
        return {
            "medicine": dict(med),
            "records": [_record(r) for r in rows],
        }


@app.get("/api/violations/latest")
def latest_violations():
    with get_conn() as conn:
        run = conn.execute("SELECT * FROM runs ORDER BY started_at DESC LIMIT 1").fetchone()
        if not run:
            return {"run": None, "violations": [], "health_scores": []}
        violations = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM violations WHERE run_id = ? ORDER BY rule_id, id",
                (run["id"],),
            ).fetchall()
        ]
        scores = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM health_scores WHERE run_id = ?",
                (run["id"],),
            ).fetchall()
        ]
        return {"run": dict(run), "violations": violations, "health_scores": scores}


@app.get("/api/healing/events")
def healing_events(limit: int = 50):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM healing_events ORDER BY id DESC LIMIT ?",
            (min(limit, 200),),
        ).fetchall()
        return {"events": [dict(r) for r in rows]}


@app.get("/api/health/collectors")
def health_collectors():
    """Current score per collector + sparkline over last 5 runs (oldest first)."""
    ids = collector_ids()
    with get_conn() as conn:
        collectors = []
        for ph in PHARMACIES:
            rows = conn.execute(
                """SELECT hs.score, hs.run_id, hs.created_at
                   FROM health_scores hs
                   JOIN runs r ON r.id = hs.run_id
                   WHERE hs.collector_id = ?
                   ORDER BY r.started_at DESC
                   LIMIT 5""",
                (ph,),
            ).fetchall()
            rows = list(reversed(rows))
            latest = rows[-1] if rows else None
            collectors.append(
                {
                    "pharmacy": ph,
                    "collector_id": ids.get(ph) or ph,
                    "score": latest["score"] if latest else None,
                    "scored_at": latest["created_at"] if latest else None,
                    "trend": [r["score"] for r in rows],
                    "run_ids": [r["run_id"] for r in rows],
                }
            )
        return {"collectors": collectors}


@app.get("/api/health/timeline")
def health_timeline(limit: int = 100):
    """Chronological mix of runs, violations, and healing events (oldest → newest)."""
    cap = min(max(limit, 1), 500)
    with get_conn() as conn:
        runs = conn.execute(
            "SELECT * FROM runs ORDER BY started_at DESC LIMIT ?", (cap,)
        ).fetchall()
        violations = conn.execute(
            "SELECT * FROM violations ORDER BY created_at DESC, id DESC LIMIT ?",
            (cap,),
        ).fetchall()
        heals = conn.execute(
            "SELECT * FROM healing_events ORDER BY timestamp DESC, id DESC LIMIT ?",
            (cap,),
        ).fetchall()

    events = []
    for r in runs:
        events.append(
            {
                "id": f"run:{r['id']}",
                "kind": "run",
                "ts": r["started_at"],
                "run_id": r["id"],
                "source": r["source"],
                "finished_at": r["finished_at"],
            }
        )
    for v in violations:
        events.append(
            {
                "id": f"violation:{v['id']}",
                "kind": "violation",
                "ts": v["created_at"],
                "run_id": v["run_id"],
                "rule_id": v["rule_id"],
                "record_id": v["record_id"],
                "pharmacy": v["pharmacy"],
                "severity": v["severity"],
                "detail": v["detail"],
            }
        )
    for h in heals:
        events.append(
            {
                "id": f"heal:{h['id']}",
                "kind": "heal",
                "ts": h["timestamp"],
                "collector_id": h["collector_id"],
                "triggered_by_rule": h["triggered_by_rule"],
                "outcome": h["outcome"],
                "selector_before": h["selector_before"],
                "selector_after": h["selector_after"],
            }
        )

    events.sort(key=lambda e: ((e["ts"] or ""), e["id"]))
    seen: set[str] = set()
    unique = []
    for e in events:
        if e["id"] in seen:
            continue
        seen.add(e["id"])
        unique.append(e)
    if len(unique) > cap:
        unique = unique[-cap:]
    return {"events": unique, "count": len(unique)}


@app.get("/api/watchlist")
def get_watchlist():
    return list_watches()


@app.post("/api/watchlist")
def post_watchlist(body: WatchIn):
    try:
        return add_watch(body)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@app.delete("/api/watchlist/{watch_id}")
def delete_watchlist(watch_id: int):
    try:
        return deactivate_watch(watch_id)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/api/alerts")
def get_alerts(limit: int = 50):
    return list_alerts(limit)


@app.post("/api/alerts/check")
def post_alerts_check(force: bool = False):
    return check_latest(force=force)


@app.post("/api/alerts/test")
def post_alerts_test():
    result = test_webhook()
    if not result["webhook"]:
        raise HTTPException(400, "set DISCORD_WEBHOOK_URL (or SLACK_WEBHOOK_URL) in .env")
    if not result["delivered"]:
        raise HTTPException(502, result.get("error") or "webhook delivery failed")
    return result
