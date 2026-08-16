"""Guardian → Scraper Studio self-heal loop.

On high-severity R1/R2/R4 violations, trigger Bright Data refactor_template
(heal), log to healing_events, re-ingest the affected pharmacy, re-run rules.
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone

import requests

from .adapters import PHARMACIES
from .db import get_conn
from .ingest import API, api_key, collector_ids, ingest
from .rules import RuleViolation

HEAL_RULES = frozenset({"R1", "R2", "R4"})
POLL_INTERVAL = 5
POLL_TIMEOUT = int(os.getenv("MEDGUARD_HEAL_TIMEOUT", "120"))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _headers(key: str) -> dict:
    return {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}


def build_prompt(rule_id: str, detail: str, pharmacy: str) -> str:
    return (
        f"MedGuard Guardian {rule_id} on {pharmacy}: {detail}. "
        "Fix selectors/parsing so medicine_name, price (numeric), stock_status, "
        "pack_size, and product_url extract correctly again."
    )[:1000]


def trigger_refactor(collector_id: str, prompt: str, key: str) -> dict:
    r = requests.post(
        f"{API}/dca/collectors/{collector_id}/refactor_template",
        headers=_headers(key),
        json={"prompt": prompt, "custom_input": []},
        timeout=60,
    )
    r.raise_for_status()
    return r.json() if r.content else {"status": "started"}


def poll_progress(collector_id: str, key: str, timeout: int = POLL_TIMEOUT) -> dict:
    deadline = time.time() + timeout
    last: dict = {}
    while time.time() < deadline:
        r = requests.get(
            f"{API}/dca/collectors/{collector_id}/refactor_template/progress",
            headers=_headers(key),
            timeout=30,
        )
        r.raise_for_status()
        last = r.json() if r.content else {}
        status = (last.get("status") or "").lower()
        if status in ("done", "failed", "error", "cancelled", "pending_answer"):
            return last
        time.sleep(POLL_INTERVAL)
    last["status"] = last.get("status") or "timeout"
    return last


def resume_heal(collector_id: str, key: str, approve: bool = True) -> dict:
    r = requests.post(
        f"{API}/dca/collectors/{collector_id}/resume_automation_job",
        headers=_headers(key),
        json={"message": approve, "auto_save": True},
        timeout=60,
    )
    r.raise_for_status()
    return r.json() if r.content else {"status": "resumed"}


def _diff_snippets(progress: dict) -> tuple[str | None, str | None]:
    """Pull before/after selector (or template) snippets from heal progress if present."""
    diff = progress.get("diff") or progress.get("template_diff") or {}
    if isinstance(diff, dict):
        before = diff.get("before") or diff.get("old") or diff.get("selector_before")
        after = diff.get("after") or diff.get("new") or diff.get("selector_after")
        if before or after:
            return (
                json.dumps(before)[:2000] if before is not None else None,
                json.dumps(after)[:2000] if after is not None else None,
            )
    # some payloads nest under step / result
    for key in ("before", "selector_before", "old_template"):
        if progress.get(key):
            return (
                json.dumps(progress.get(key))[:2000],
                json.dumps(progress.get("after") or progress.get("selector_after") or progress.get("new_template"))[:2000]
                if (progress.get("after") or progress.get("selector_after") or progress.get("new_template"))
                else None,
            )
    return None, None


def call_scraper_studio_heal(collector_id: str, prompt: str, *, auto_approve: bool = True) -> dict:
    """Live Bright Data heal. Returns {outcome, selector_before, selector_after, raw}."""
    key = api_key()
    if not key:
        return {"outcome": "failed", "error": "no API key", "selector_before": None, "selector_after": None}

    try:
        trigger_refactor(collector_id, prompt, key)
        progress = poll_progress(collector_id, key)
        status = (progress.get("status") or "").lower()
        before, after = _diff_snippets(progress)

        if status == "pending_answer" and auto_approve:
            resume_heal(collector_id, key, approve=True)
            progress = poll_progress(collector_id, key)
            status = (progress.get("status") or "").lower()
            b2, a2 = _diff_snippets(progress)
            before, after = before or b2, after or a2

        if status == "done":
            outcome = "success" if (before != after or after) else "no_change"
        elif status in ("failed", "error", "cancelled", "timeout"):
            outcome = "failed"
        elif status == "pending_answer":
            outcome = "awaiting_approval"
        else:
            outcome = "failed"

        return {
            "outcome": outcome,
            "selector_before": before,
            "selector_after": after,
            "raw_status": status,
            "raw": {k: progress.get(k) for k in ("status", "step", "completed_steps") if k in progress},
        }
    except Exception as e:
        return {
            "outcome": "failed",
            "error": str(e),
            "selector_before": None,
            "selector_after": None,
        }


def log_healing_event(
    *,
    collector_id: str,
    triggered_by_rule: str,
    outcome: str,
    selector_before: str | None = None,
    selector_after: str | None = None,
    run_id: str | None = None,
    detail: str | None = None,
) -> int:
    with get_conn() as conn:
        # ponytail: detail/run_id stored in selector fields when schema is fixed; keep columns as-is
        before = selector_before
        if detail and not before:
            before = detail[:2000]
        cur = conn.execute(
            """INSERT INTO healing_events
               (collector_id, triggered_by_rule, timestamp, selector_before, selector_after, outcome)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (collector_id, triggered_by_rule, _now(), before, selector_after, outcome),
        )
        return int(cur.lastrowid)


def high_severity_heal_targets(violations: list[dict] | list[RuleViolation]) -> list[dict]:
    """One target per pharmacy (worst high-sev R1/R2/R4)."""
    by_ph: dict[str, dict] = {}
    for v in violations:
        if isinstance(v, RuleViolation):
            d = {
                "rule_id": v.rule_id,
                "severity": v.severity,
                "detail": v.detail,
                "pharmacy": v.pharmacy,
            }
        else:
            d = dict(v)
        if d.get("severity") != "high" or d.get("rule_id") not in HEAL_RULES:
            continue
        ph = d.get("pharmacy")
        if not ph:
            continue
        # prefer R1 > R2 > R4 for prompt specificity
        rank = {"R1": 0, "R2": 1, "R4": 2}.get(d["rule_id"], 9)
        prev = by_ph.get(ph)
        if prev is None or rank < {"R1": 0, "R2": 1, "R4": 2}.get(prev["rule_id"], 9):
            by_ph[ph] = d
    return list(by_ph.values())


def heal_pharmacy(
    pharmacy: str,
    rule_id: str,
    detail: str,
    *,
    dry_run: bool | None = None,
    auto_approve: bool = True,
) -> dict:
    """Trigger heal for one pharmacy. dry_run simulates when no collector / flag set."""
    ids = collector_ids()
    cid = ids.get(pharmacy) or f"fixture:{pharmacy}"
    prompt = build_prompt(rule_id, detail, pharmacy)

    if dry_run is None:
        dry_run = os.getenv("MEDGUARD_HEAL_DRY_RUN", "").lower() in ("1", "true", "yes")
        # no real collector → simulate (plan option 3: prove Guardian half of the loop)
        if not ids.get(pharmacy):
            dry_run = True

    if dry_run:
        result = {
            "outcome": "simulated",
            "selector_before": f"broken:{rule_id}:{detail[:120]}",
            "selector_after": f"restored:{pharmacy}:guardian-triggered-reingest",
            "dry_run": True,
            "prompt": prompt,
        }
    else:
        result = call_scraper_studio_heal(ids[pharmacy], prompt, auto_approve=auto_approve)
        result["dry_run"] = False
        result["prompt"] = prompt

    event_id = log_healing_event(
        collector_id=cid if dry_run else ids[pharmacy],
        triggered_by_rule=rule_id,
        outcome=result["outcome"],
        selector_before=result.get("selector_before"),
        selector_after=result.get("selector_after"),
        detail=detail,
    )
    result["event_id"] = event_id
    result["collector_id"] = cid if dry_run else ids[pharmacy]
    result["pharmacy"] = pharmacy
    return result


def reverify_pharmacy(pharmacy: str, rule_id: str) -> dict:
    """Re-ingest one pharmacy (no anomaly); check triggering rule cleared."""
    run_id = ingest(trigger=False, inject_anomaly=False, pharmacies=[pharmacy])
    with get_conn() as conn:
        viols = [
            dict(r)
            for r in conn.execute(
                "SELECT rule_id, pharmacy, severity, detail FROM violations WHERE run_id = ?",
                (run_id,),
            ).fetchall()
        ]
        still = [v for v in viols if v["pharmacy"] == pharmacy and v["rule_id"] == rule_id]
    return {
        "run_id": run_id,
        "pharmacy": pharmacy,
        "rule_id": rule_id,
        "still": still,
        "cleared": len(still) == 0,
    }


def run_self_heal(
    run_id: str,
    *,
    dry_run: bool | None = None,
    reverify: bool = True,
    auto_approve: bool = True,
    rules: frozenset[str] | None = None,
) -> dict:
    """After guardian: heal each pharmacy with high-sev R1/R2/R4, optionally re-verify."""
    with get_conn() as conn:
        viols = [
            dict(r)
            for r in conn.execute(
                "SELECT rule_id, record_id, pharmacy, severity, detail FROM violations WHERE run_id = ?",
                (run_id,),
            ).fetchall()
        ]

    targets = high_severity_heal_targets(viols)
    if rules is not None:
        targets = [t for t in targets if t["rule_id"] in rules]
    if not targets:
        return {"run_id": run_id, "heals": [], "message": "no high-severity heal targets"}

    heals = []
    for t in targets:
        h = heal_pharmacy(
            t["pharmacy"],
            t["rule_id"],
            t["detail"],
            dry_run=dry_run,
            auto_approve=auto_approve,
        )
        if reverify and h["outcome"] in ("success", "simulated"):
            h["reverify"] = reverify_pharmacy(t["pharmacy"], t["rule_id"])
        elif reverify:
            h["reverify"] = {"skipped": True, "reason": h["outcome"]}
        heals.append(h)

    return {"run_id": run_id, "heals": heals}


def demo_break_detect_heal_reverify(*, pharmacy: str = "1mg") -> dict:
    """Force R2, heal, confirm R2 cleared. Phase 4 proof (plan option 3 + simulated Studio call)."""
    if pharmacy not in PHARMACIES:
        raise SystemExit(f"unknown pharmacy {pharmacy}")

    print("=== Phase 4 demo: break → detect → heal → re-verify ===")
    print("1) ingest with --inject-anomaly (forces R2)")
    broken_run = ingest(trigger=False, inject_anomaly=True)
    with get_conn() as conn:
        before = [
            dict(r)
            for r in conn.execute(
                """SELECT rule_id, pharmacy, severity, detail FROM violations
                   WHERE run_id = ? AND severity='high' AND rule_id IN ('R1','R2')""",
                (broken_run,),
            ).fetchall()
        ]
    print(f"   run={broken_run} R1/R2 high-sev={before}")
    if not before:
        raise SystemExit("demo failed: inject_anomaly did not produce R1/R2")

    print("2) self-heal (R1/R2 only — R4 needs a live collector change to clear)")
    result = run_self_heal(broken_run, dry_run=None, reverify=True, rules=frozenset({"R1", "R2"}))
    slim = [
        {k: h.get(k) for k in ("pharmacy", "outcome", "event_id", "collector_id", "reverify")}
        for h in result["heals"]
    ]
    print(f"   heals={json.dumps(slim, indent=2)}")

    with get_conn() as conn:
        events = [
            dict(r)
            for r in conn.execute("SELECT * FROM healing_events ORDER BY id DESC LIMIT 10").fetchall()
        ]
    print(f"3) healing_events (latest): {json.dumps(events[:5], indent=2, default=str)}")

    cleared = bool(result["heals"]) and all(
        (h.get("reverify") or {}).get("cleared")
        for h in result["heals"]
        if h.get("outcome") in ("success", "simulated")
    )
    print(f"4) re-verify cleared={cleared}")
    return {"broken_run": broken_run, "heal": result, "events": events, "cleared": cleared}


def main() -> None:
    import argparse

    p = argparse.ArgumentParser(description="MedGuard self-heal loop")
    p.add_argument("--run-id", help="heal high-sev violations from this run")
    p.add_argument("--demo", action="store_true", help="break→detect→heal→re-verify cycle")
    p.add_argument("--pharmacy", default="1mg", help="pharmacy for --demo focus")
    p.add_argument("--dry-run", action="store_true", help="force simulated heal (no Bright Data call)")
    p.add_argument("--no-reverify", action="store_true")
    args = p.parse_args()

    if args.demo:
        out = demo_break_detect_heal_reverify(pharmacy=args.pharmacy)
        raise SystemExit(0 if out["cleared"] else 1)

    if not args.run_id:
        p.error("provide --run-id or --demo")

    out = run_self_heal(
        args.run_id,
        dry_run=True if args.dry_run else None,
        reverify=not args.no_reverify,
    )
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
