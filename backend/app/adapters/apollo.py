from .common import normalize_record

# Apollo: specialPrice vs price(MRP), inStock bool
def adapt(raw: dict) -> dict:
    return normalize_record(raw, extra={
        "medicine_name": ["productName", "name"],
        "price": ["specialPrice", "sellingPrice", "price"],
        "mrp": ["mrp", "price"],
        "stock_status": ["inStock", "isInStock", "stock_status"],
        "pack_size": ["packSize", "pack_size"],
        "product_url": ["url", "pdpUrl"],
    })
