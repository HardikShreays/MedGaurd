from .common import normalize_record

# 1mg: ₹-prefixed strings, "In Stock", pack as "strip of N tablets"
def adapt(raw: dict) -> dict:
    return normalize_record(raw, extra={
        "pack_size": ["pack_size", "packaging"],
        "stock_status": ["stock_status", "availability"],
    })
