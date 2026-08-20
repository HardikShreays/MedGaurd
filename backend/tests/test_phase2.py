"""Adapter + matcher checks. Run: python tests/test_phase2.py (from backend/)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.adapters import ADAPTERS
from app.adapters.common import parse_price, parse_stock
from app.catalog import MEDICINES
from app.matcher import match_record
from app.models import StockStatus

assert parse_price("₹1,234.50") == 1234.50
assert parse_price("Rs. 38") == 38.0
assert parse_price(42) == 42.0
assert parse_stock("Notify me") == StockStatus.OUT_OF_STOCK
assert parse_stock("In Stock") == StockStatus.IN_STOCK
assert parse_stock(True) == StockStatus.IN_STOCK

r = ADAPTERS["1mg"]({"medicine_name": "Glycomet 500mg Tablet", "price": "₹38.5", "mrp": "₹45", "stock_status": "In Stock"})
assert r["price"] == 38.5 and r["mrp"] == 45.0 and r["stock_status"] == StockStatus.IN_STOCK
assert r["discount_percent"] == 14.44 or abs(r["discount_percent"] - 14.44) < 0.1

r = ADAPTERS["pharmeasy"]({"product_name": "Thyronorm 50mcg Tablet", "salePrice": 141.5, "mrp": 188.0, "isAvailable": True, "brand": "Thyronorm"})
assert r["price"] == 141.5 and r["stock_status"] == StockStatus.IN_STOCK

r = ADAPTERS["netmeds"]({"name": "Amlong 5mg Tablet", "final_price": "Rs. 32", "mrp": "Rs. 40", "stock": "In Stock", "composition": "Amlodipine"})
assert r["price"] == 32.0 and r["generic_name"] == "Amlodipine"

r = ADAPTERS["apollo"]({"productName": "Atorva 10 Tablet", "specialPrice": 48.2, "price": 60, "inStock": False})
assert r["price"] == 48.2 and r["mrp"] == 60.0 and r["stock_status"] == StockStatus.OUT_OF_STOCK

catalog = [{"id": i + 1, **m, "brands": json.dumps(m["brands"])} for i, m in enumerate(MEDICINES)]

cases = [
    ({"medicine_name": "Glycomet 500mg Tablet 20's", "brand": "Glycomet"}, "Metformin 500mg"),
    ({"medicine_name": "Glycomet 1gm Tablet", "brand": "Glycomet"}, "Metformin 1000mg"),
    ({"medicine_name": "Basalog Injection 100IU", "brand": "Basalog"}, "Insulin Glargine"),
    ({"medicine_name": "Thyronorm 50mcg Tablet", "brand": "Thyronorm"}, "Levothyroxine 50mcg"),
    ({"medicine_name": "Augmentin 625 Duo Tablet", "brand": "Augmentin"}, "Amoxicillin Clavulanic Acid 625mg"),
    ({"medicine_name": "Mox 500mg Capsule", "brand": "Mox"}, "Amoxicillin 500mg"),
    ({"medicine_name": "Volini Pain Relief Spray"}, None),
]
for rec, expected in cases:
    mid, unmatched = match_record(rec, catalog)
    if expected is None:
        assert unmatched and mid is None, rec
    else:
        got = next(m["generic_name"] for m in catalog if m["id"] == mid)
        assert got == expected and not unmatched, (rec, got, unmatched)

print("ok")
