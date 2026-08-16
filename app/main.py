from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from .db import get_conn, init
from .models import MedicineRecord


@asynccontextmanager
async def lifespan(app: FastAPI):
    init()
    yield


app = FastAPI(title="MedGuard", lifespan=lifespan)


def _record(row) -> dict:
    return MedicineRecord.model_validate(dict(row)).model_dump(mode="json")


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
