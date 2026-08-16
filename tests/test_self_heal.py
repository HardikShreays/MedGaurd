"""Minimal checks for Phase 4 self-heal helpers. Run: python tests/test_self_heal.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.rules import RuleViolation
from app.self_heal import build_prompt, high_severity_heal_targets


def test_targets_dedupe_and_filter():
    vs = [
        RuleViolation("R2", 1, "high", "price ≤ 0", "1mg"),
        RuleViolation("R4", None, "high", "stale", "1mg"),
        RuleViolation("R5", 2, "low", "band", "1mg"),
        RuleViolation("R2", 3, "high", "bad", "apollo"),
        RuleViolation("R3", 4, "medium", "stock", "netmeds"),
    ]
    targets = high_severity_heal_targets(vs)
    assert {t["pharmacy"] for t in targets} == {"1mg", "apollo"}
    one = next(t for t in targets if t["pharmacy"] == "1mg")
    assert one["rule_id"] == "R2"  # R2 preferred over R4


def test_prompt_truncated():
    p = build_prompt("R1", "x" * 2000, "1mg")
    assert len(p) <= 1000
    assert "R1" in p and "1mg" in p


if __name__ == "__main__":
    test_targets_dedupe_and_filter()
    test_prompt_truncated()
    print("ok")
