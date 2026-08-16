"""Guardian R1–R5 against synthetic bad data. Run: python tests/test_rules.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.health_score import SEVERITY_WEIGHT, score_for_violations, scores_by_pharmacy
from app.rules import (
    RuleViolation,
    batch_hash,
    evaluate,
    r1_schema_completeness,
    r2_price_sanity,
    r3_stock_logic,
    r4_staleness,
    r5_cross_pharmacy,
)

BASE = {
    "id": 1,
    "medicine_name": "Glycomet 500mg",
    "generic_name": "Metformin",
    "brand": "Glycomet",
    "pharmacy": "1mg",
    "pack_size": "20 tablets",
    "price": 38.5,
    "mrp": 45.0,
    "discount_percent": 14.4,
    "stock_status": "in_stock",
    "manufacturer": "USV",
    "product_url": "https://example.com/1",
    "medicine_id": 1,
    "scraped_at": "2026-08-16T10:00:00+00:00",
    "run_id": "run-a",
}


def test_r1_missing_key():
    bad = {k: v for k, v in BASE.items() if k != "stock_status"}
    vs = r1_schema_completeness([bad])
    assert len(vs) == 1 and vs[0].rule_id == "R1" and "stock_status" in vs[0].detail


def test_r2_non_numeric_and_negative():
    bad_str = {**BASE, "price": "In Stock"}
    bad_neg = {**BASE, "id": 2, "price": -5}
    vs = r2_price_sanity([bad_str, bad_neg])
    assert any(v.detail.startswith("non-numeric") for v in vs)
    assert any("≤ 0" in v.detail for v in vs)


def test_r2_sigma_outlier():
    history = [
        {**BASE, "id": i, "price": 40.0 + (i % 3) * 0.5, "scraped_at": "2026-08-15T10:00:00+00:00"}
        for i in range(10)
    ]
    outlier = {**BASE, "id": 99, "price": 500.0}
    vs = r2_price_sanity([outlier], history=history)
    assert len(vs) == 1 and vs[0].rule_id == "R2" and ("outside" in vs[0].detail or "≠" in vs[0].detail)


def test_r3_stock_logic():
    null_price = {**BASE, "price": None, "stock_status": "in_stock"}
    atc = {
        **BASE,
        "id": 2,
        "stock_status": "out_of_stock",
        "price": 10.0,
        "add_to_cart": True,
    }
    vs = r3_stock_logic([null_price, atc])
    assert len(vs) == 2
    assert all(v.rule_id == "R3" for v in vs)


def test_r4_staleness():
    batch = [BASE]
    h = batch_hash(batch)
    assert r4_staleness(batch, prior_hashes=[h]) == []  # only 2 identical so far
    vs = r4_staleness(batch, prior_hashes=[h, h])  # + current = 3
    assert len(vs) == 1 and vs[0].rule_id == "R4"


def test_r5_cross_pharmacy():
    cheap = {**BASE, "pharmacy": "1mg", "price": 5.0, "medicine_id": 1, "pack_size": "20's"}
    mid = {**BASE, "id": 2, "pharmacy": "pharmeasy", "price": 40.0, "medicine_id": 1, "pack_size": "20's"}
    expensive = {
        **BASE,
        "id": 3,
        "pharmacy": "apollo",
        "price": 500.0,
        "medicine_id": 1,
        "pack_size": "20's",
    }
    vs = r5_cross_pharmacy([cheap, mid, expensive])
    assert any(v.rule_id == "R5" for v in vs)
    assert any(v.pharmacy == "1mg" for v in vs)  # ₹5 vs median
    assert any(v.pharmacy == "apollo" for v in vs)  # ₹500 vs median


def test_health_score():
    vs = [
        RuleViolation("R1", 1, "high", "x", "1mg"),
        RuleViolation("R5", 2, "low", "y", "1mg"),
    ]
    expected = 100 - SEVERITY_WEIGHT["high"] - SEVERITY_WEIGHT["low"]
    assert score_for_violations(vs) == expected
    assert scores_by_pharmacy(["1mg", "apollo"], vs)["1mg"] == expected
    assert scores_by_pharmacy(["1mg", "apollo"], vs)["apollo"] == 100.0


def test_evaluate_wires_all():
    bad = {k: v for k, v in BASE.items() if k != "manufacturer"}
    bad["price"] = 0
    vs = evaluate([bad])
    assert {v.rule_id for v in vs} >= {"R1", "R2"}


if __name__ == "__main__":
    test_r1_missing_key()
    test_r2_non_numeric_and_negative()
    test_r2_sigma_outlier()
    test_r3_stock_logic()
    test_r4_staleness()
    test_r5_cross_pharmacy()
    test_health_score()
    test_evaluate_wires_all()
    print("ok")
