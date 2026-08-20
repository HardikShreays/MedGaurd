"""Weighted health score per collector (pharmacy) per run."""

from __future__ import annotations

from .rules import RuleViolation

# ponytail: fixed weights until Phase 5 needs tunables
SEVERITY_WEIGHT = {"high": 15, "medium": 8, "low": 3}


def score_for_violations(violations: list[RuleViolation]) -> float:
    total = sum(SEVERITY_WEIGHT.get(v.severity, 3) for v in violations)
    return max(0.0, min(100.0, 100.0 - total))


def scores_by_pharmacy(
    pharmacies: list[str],
    violations: list[RuleViolation],
) -> dict[str, float]:
    by_ph: dict[str, list[RuleViolation]] = {p: [] for p in pharmacies}
    for v in violations:
        ph = v.pharmacy
        if ph in by_ph:
            by_ph[ph].append(v)
        elif ph is None:
            # collector-level (e.g. R4 without pharmacy) — skip or apply all
            pass
        else:
            by_ph.setdefault(ph, []).append(v)
    # R4 always has pharmacy set; orphan high-sev with no pharmacy hits all
    orphans = [v for v in violations if v.pharmacy is None]
    out = {}
    for ph, vs in by_ph.items():
        out[ph] = score_for_violations(vs + orphans)
    return out
