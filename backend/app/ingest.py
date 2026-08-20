"""Pull collector output (or local fixtures), normalize, match, write records.

Usage:
    python -m app.ingest
    python -m app.ingest --trigger   # start new Scraper Studio runs (needs collector IDs)
"""

from __future__ import annotations

import argparse
import json
import os
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import requests

from .adapters import ADAPTERS, PHARMACIES
from .catalog import MEDICINES, SEARCH_URLS
from .db import BACKEND, ROOT, db_path, get_conn, init, load_medicines
from .guardian import run_guardian
from .matcher import match_record
from .models import MedicineRecord

API = "https://api.brightdata.com"


def api_key() -> str | None:
    if os.getenv("BRIGHTDATA_API_KEY"):
        return os.getenv("BRIGHTDATA_API_KEY")
    for p in (
        Path.home() / "Library/Application Support/brightdata-cli/credentials.json",
        Path.home() / ".config/brightdata-cli/credentials.json",
    ):
        if p.exists():
            return json.loads(p.read_text()).get("api_key")
    return None


def collector_ids() -> dict[str, str]:
    parts = [p.strip() for p in os.getenv("BRIGHTDATA_COLLECTOR_IDS", "").split(",") if p.strip()]
    return dict(zip(PHARMACIES, parts))


def as_records(data) -> list[dict]:
    if isinstance(data, list):
        if data and isinstance(data[0], list):
            return [x for row in data for x in row if isinstance(x, dict)]
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        for k in ("data", "records", "results", "items"):
            if isinstance(data.get(k), list):
                return as_records(data[k])
        if data.get("status") in ("building", "running"):
            return []
        return [data]
    return []


def fetch_dataset(job_id: str, key: str) -> list[dict] | None:
    r = requests.get(
        f"{API}/dca/dataset",
        params={"id": job_id},
        headers={"Authorization": f"Bearer {key}"},
        timeout=60,
    )
    if r.status_code == 202:
        return None
    r.raise_for_status()
    body = r.json()
    if isinstance(body, dict) and body.get("status") in ("building", "running"):
        return None
    return as_records(body)


def fetch_latest_job(collector_id: str, key: str) -> list[dict] | None:
    today = date.today()
    r = requests.get(
        f"{API}/dca/collector/jobs",
        params={
            "collector": collector_id,
            "from_date": (today - timedelta(days=16)).isoformat(),
            "to_date": today.isoformat(),
            "sort_asc": -1,
            "limit": 10,
        },
        headers={"Authorization": f"Bearer {key}"},
        timeout=30,
    )
    r.raise_for_status()
    payload = r.json()
    jobs = payload.get("data", payload) if isinstance(payload, dict) else payload
    if not isinstance(jobs, list):
        return None
    for job in jobs:
        if job.get("status") in ("done", "ready", "finished") and (job.get("data_lines") or 1) > 0:
            rows = fetch_dataset(job["id"], key)
            if rows:
                return rows
    return None


def search_inputs(pharmacy: str) -> list[dict]:
    tmpl = SEARCH_URLS[pharmacy]
    return [{"url": tmpl.format(q=quote(m["brands"][0]))} for m in MEDICINES[:15]]


def trigger_and_wait(collector_id: str, pharmacy: str, key: str) -> list[dict]:
    r = requests.post(
        f"{API}/dca/trigger",
        params={"collector": collector_id, "queue_next": 1},
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json=search_inputs(pharmacy),
        timeout=60,
    )
    r.raise_for_status()
    job_id = r.json()["collection_id"]
    print(f"  triggered {pharmacy} job {job_id}, polling…")
    for _ in range(120):
        rows = fetch_dataset(job_id, key)
        if rows is not None:
            return rows
        time.sleep(5)
    raise TimeoutError(f"{pharmacy} job {job_id} timed out")


def load_local(pharmacy: str) -> tuple[list[dict], str] | None:
    for path in (
        ROOT / "docs" / "sample_output" / f"{pharmacy}.json",
        BACKEND / "fixtures" / f"{pharmacy}.json",
    ):
        if path.exists():
            return as_records(json.loads(path.read_text())), str(path)
    return None


def load_pharmacy(pharmacy: str, trigger: bool) -> tuple[list[dict], str]:
    cid = collector_ids().get(pharmacy)
    key = api_key()
    if cid and key:
        try:
            rows = trigger_and_wait(cid, pharmacy, key) if trigger else fetch_latest_job(cid, key)
            if rows:
                return rows, f"brightdata:{cid}"
        except Exception as e:
            print(f"  live fetch failed for {pharmacy}: {e}")
    local = load_local(pharmacy)
    if local:
        return local
    raise SystemExit(
        f"No data for {pharmacy}. Set BRIGHTDATA_COLLECTOR_IDS or add "
        f"docs/sample_output/{pharmacy}.json / backend/fixtures/{pharmacy}.json"
    )


def ingest(
    trigger: bool = False,
    inject_anomaly: bool = False,
    pharmacies: list[str] | None = None,
    self_heal: bool = False,
) -> str:
    init()
    run_id = str(uuid.uuid4())
    started = datetime.now(timezone.utc).isoformat()
    sources = []
    unmatched = total = 0
    targets = pharmacies or list(PHARMACIES)

    with get_conn() as conn:
        conn.execute(
            "INSERT INTO runs (id, started_at, source) VALUES (?, ?, ?)",
            (run_id, started, "pending"),
        )
        medicines = load_medicines(conn)

        for pharmacy in targets:
            rows, source = load_pharmacy(pharmacy, trigger)
            sources.append(f"{pharmacy}={source}")
            print(f"{pharmacy}: {len(rows)} raw rows from {source}")
            adapt = ADAPTERS[pharmacy]
            for raw in rows:
                rec = adapt(raw)
                rec["pharmacy"] = pharmacy
                rec["run_id"] = run_id
                record = MedicineRecord.model_validate(rec)
                mid, flag = match_record(record.model_dump(), medicines)
                record.medicine_id = mid
                record.unmatched = flag
                total += 1
                unmatched += int(flag)
                conn.execute(
                    """INSERT INTO records (
                        run_id, medicine_id, unmatched, pharmacy, medicine_name, generic_name,
                        brand, pack_size, price, mrp, discount_percent, stock_status,
                        manufacturer, product_url, scraped_at
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        record.run_id,
                        record.medicine_id,
                        int(record.unmatched),
                        record.pharmacy,
                        record.medicine_name,
                        record.generic_name,
                        record.brand,
                        record.pack_size,
                        record.price,
                        record.mrp,
                        record.discount_percent,
                        record.stock_status,
                        record.manufacturer,
                        record.product_url,
                        record.scraped_at.isoformat()
                        if isinstance(record.scraped_at, datetime)
                        else str(record.scraped_at),
                    ),
                )

        conn.execute(
            "UPDATE runs SET finished_at = ?, source = ? WHERE id = ?",
            (datetime.now(timezone.utc).isoformat(), ",".join(sources), run_id),
        )

    matched = total - unmatched
    rate = (matched / total * 100) if total else 0
    print(f"run {run_id}")
    print(f"db {db_path()}")
    print(f"{total} records  matched {matched} ({rate:.0f}%)  unmatched {unmatched}")
    if rate < 80:
        print("WARNING: match rate below 80%")

    summary = run_guardian(run_id, inject_anomaly=inject_anomaly)
    print(
        f"guardian: {summary['violation_count']} violations {summary['by_rule']} "
        f"scores={summary['scores']}"
        + (" (injected anomaly)" if summary["injected_anomaly"] else "")
    )

    from .alerts import check_alerts

    al = check_alerts(run_id)
    print(f"alerts: {al['fired']} fired delivered={al['delivered']} webhook={al['webhook']}")

    if self_heal:
        # lazy import avoids cycle with self_heal → ingest
        from .self_heal import run_self_heal

        heal = run_self_heal(run_id)
        print(f"self_heal: {len(heal.get('heals', []))} attempts {heal.get('message', '')}")
        for h in heal.get("heals", []):
            rv = h.get("reverify") or {}
            print(
                f"  {h.get('pharmacy')}: {h.get('outcome')} event={h.get('event_id')} "
                f"cleared={rv.get('cleared')}"
            )

    return run_id


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--trigger", action="store_true", help="trigger new collector runs instead of latest job")
    p.add_argument(
        "--inject-anomaly",
        action="store_true",
        help="corrupt one price to ≤0 so R2 fires (Phase 3 verification)",
    )
    p.add_argument(
        "--self-heal",
        action="store_true",
        help="after guardian, trigger Scraper Studio heal on high-sev R1/R2/R4",
    )
    p.add_argument(
        "--pharmacy",
        action="append",
        dest="pharmacies",
        help="limit ingest to one pharmacy (repeatable); used by self-heal re-verify",
    )
    args = p.parse_args()
    ingest(
        trigger=args.trigger,
        inject_anomaly=args.inject_anomaly,
        pharmacies=args.pharmacies,
        self_heal=args.self_heal,
    )


if __name__ == "__main__":
    main()
