"""Run Guardian rules after ingest; persist violations + health scores."""

from __future__ import annotations

from datetime import datetime, timezone

from .adapters import PHARMACIES
from .db import get_conn
from .health_score import scores_by_pharmacy
from .rules import batch_hash, evaluate


def _row_dict(row) -> dict:
    return dict(row)


def prior_hashes(conn, pharmacy: str, exclude_run_id: str, limit: int = 5) -> list[str]:
    """Oldest→newest hashes of recent runs for this pharmacy (excluding current)."""
    runs = conn.execute(
        """
        SELECT DISTINCT r.id, r.started_at
        FROM runs r
        JOIN records rec ON rec.run_id = r.id
        WHERE rec.pharmacy = ? AND r.id != ?
        ORDER BY r.started_at DESC
        LIMIT ?
        """,
        (pharmacy, exclude_run_id, limit),
    ).fetchall()
    hashes: list[str] = []
    # reverse to oldest→newest for R4 window
    for run in reversed(runs):
        rows = conn.execute(
            "SELECT * FROM records WHERE run_id = ? AND pharmacy = ?",
            (run["id"], pharmacy),
        ).fetchall()
        hashes.append(batch_hash([_row_dict(r) for r in rows]))
    return hashes


def run_guardian(run_id: str, inject_anomaly: bool = False) -> dict:
    """Evaluate rules for a finished run. Returns summary dict."""
    now = datetime.now(timezone.utc).isoformat()

    with get_conn() as conn:
        batch_rows = conn.execute(
            "SELECT * FROM records WHERE run_id = ?", (run_id,)
        ).fetchall()
        batch = [_row_dict(r) for r in batch_rows]

        if inject_anomaly and batch:
            # force at least one R2 fire for demo/verification when data is clean
            victim = dict(batch[0])
            victim["price"] = -1.0
            victim["id"] = batch[0]["id"]
            batch = [victim if r["id"] == victim["id"] else r for r in batch]
            conn.execute("UPDATE records SET price = -1 WHERE id = ?", (victim["id"],))

        history = [
            _row_dict(r)
            for r in conn.execute(
                "SELECT * FROM records WHERE run_id != ? ORDER BY scraped_at DESC LIMIT 5000",
                (run_id,),
            ).fetchall()
        ]

        prior = {ph: prior_hashes(conn, ph, run_id) for ph in PHARMACIES}
        violations = evaluate(batch, history=history, prior_hashes_by_pharmacy=prior)

        conn.execute("DELETE FROM violations WHERE run_id = ?", (run_id,))
        for v in violations:
            conn.execute(
                """INSERT INTO violations
                   (run_id, rule_id, record_id, pharmacy, severity, detail, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (run_id, v.rule_id, v.record_id, v.pharmacy, v.severity, v.detail, now),
            )

        scores = scores_by_pharmacy(list(PHARMACIES), violations)
        conn.execute("DELETE FROM health_scores WHERE run_id = ?", (run_id,))
        for ph, score in scores.items():
            conn.execute(
                """INSERT INTO health_scores (collector_id, run_id, score, created_at)
                   VALUES (?, ?, ?, ?)""",
                (ph, run_id, score, now),
            )

    by_rule: dict[str, int] = {}
    for v in violations:
        by_rule[v.rule_id] = by_rule.get(v.rule_id, 0) + 1

    return {
        "run_id": run_id,
        "violation_count": len(violations),
        "by_rule": by_rule,
        "scores": scores,
        "injected_anomaly": inject_anomaly,
    }
