from .common import normalize_record

# Netmeds: Rs. prefix, product_pack, composition as generic
def adapt(raw: dict) -> dict:
    return normalize_record(raw, extra={
        "medicine_name": ["display_name", "name"],
        "generic_name": ["composition", "generic_name"],
        "price": ["final_price", "offer_price", "price"],
        "mrp": ["mrp", "price"],
        "pack_size": ["product_pack", "pack_size"],
        "stock_status": ["stock", "stock_status"],
        "product_url": ["url", "canonical_url"],
    })
