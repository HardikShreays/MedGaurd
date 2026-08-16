import re
from datetime import datetime, timezone

from ..models import StockStatus

_NUM = re.compile(r"(\d+(?:\.\d+)?)")

DEFAULT_ALIASES = {
    "medicine_name": ["medicine_name", "name", "title", "product_name", "productName"],
    "generic_name": ["generic_name", "generic", "salt", "composition", "salt_composition"],
    "brand": ["brand", "brand_name", "brandName"],
    "pack_size": ["pack_size", "pack", "packaging", "packSize", "product_pack"],
    "price": ["price", "selling_price", "sellingPrice", "salePrice", "specialPrice", "final_price", "offer_price"],
    "mrp": ["mrp", "MRP", "list_price", "listPrice", "mrpDecimal", "max_price"],
    "discount_percent": ["discount_percent", "discount", "discountPercent", "discount_percentage"],
    "stock_status": ["stock_status", "stock", "availability", "available", "inStock", "in_stock", "isAvailable"],
    "manufacturer": ["manufacturer", "mfg", "company", "marketer", "manufacturerName"],
    "product_url": ["product_url", "url", "link", "productUrl"],
    "scraped_at": ["scraped_at", "timestamp", "collected_at"],
}


def parse_price(v) -> float | None:
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = (
        str(v)
        .replace(",", "")
        .replace("₹", "")
        .replace("Rs.", "")
        .replace("Rs", "")
        .replace("INR", "")
        .strip()
    )
    m = _NUM.search(s)
    return float(m.group(1)) if m else None


def parse_discount(v) -> float | None:
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = _NUM.search(str(v))
    return float(m.group(1)) if m else None


def parse_stock(v) -> StockStatus:
    if v is None or v == "":
        return StockStatus.UNKNOWN
    if isinstance(v, bool):
        return StockStatus.IN_STOCK if v else StockStatus.OUT_OF_STOCK
    s = str(v).lower().strip()
    if s in ("1", "true", "yes"):
        return StockStatus.IN_STOCK
    if s in ("0", "false", "no"):
        return StockStatus.OUT_OF_STOCK
    if any(x in s for x in ("out of stock", "oos", "notify", "unavailable", "sold out")):
        return StockStatus.OUT_OF_STOCK
    if any(x in s for x in ("in stock", "available", "add to cart", "in_stock")):
        return StockStatus.IN_STOCK
    return StockStatus.UNKNOWN


def _pick(raw: dict, keys: list[str]):
    lower = {str(k).lower(): v for k, v in raw.items()}
    for k in keys:
        v = raw.get(k)
        if v is None:
            v = lower.get(k.lower())
        if v is not None and v != "":
            return v
    return None


def _flatten(raw: dict) -> dict:
    out = dict(raw)
    inp = raw.get("input")
    if isinstance(inp, dict):
        for k, v in inp.items():
            out.setdefault(k, v)
    return out


def normalize_record(raw: dict, extra: dict | None = None) -> dict:
    raw = _flatten(raw)
    aliases = {k: list(v) for k, v in DEFAULT_ALIASES.items()}
    if extra:
        for k, vs in extra.items():
            aliases[k] = list(vs) + aliases[k]

    price_raw = _pick(raw, aliases["price"])
    mrp_raw = _pick(raw, aliases["mrp"])
    price = parse_price(price_raw)
    mrp = parse_price(mrp_raw)
    if mrp_raw is price_raw:
        mrp = None

    discount = parse_discount(_pick(raw, aliases["discount_percent"]))
    if discount is None and price is not None and mrp and mrp > 0:
        discount = round((mrp - price) / mrp * 100, 2)

    scraped = _pick(raw, aliases["scraped_at"])
    if not scraped:
        scraped = datetime.now(timezone.utc)

    return {
        "medicine_name": _pick(raw, aliases["medicine_name"]),
        "generic_name": _pick(raw, aliases["generic_name"]),
        "brand": _pick(raw, aliases["brand"]),
        "pack_size": _pick(raw, aliases["pack_size"]),
        "price": price,
        "mrp": mrp if mrp != price else mrp,
        "discount_percent": discount,
        "stock_status": parse_stock(_pick(raw, aliases["stock_status"])),
        "manufacturer": _pick(raw, aliases["manufacturer"]),
        "product_url": _pick(raw, aliases["product_url"]),
        "scraped_at": scraped,
    }
