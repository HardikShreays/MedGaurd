from .common import normalize_record

# PharmEasy: salePrice / isAvailable / product_name
def adapt(raw: dict) -> dict:
    return normalize_record(raw, extra={
        "medicine_name": ["product_name", "productName"],
        "price": ["salePrice", "sale_price", "our_price"],
        "mrp": ["mrp", "mrpDecimal"],
        "stock_status": ["isAvailable", "availability"],
        "pack_size": ["packSize", "measurementUnit"],
        "discount_percent": ["discountPercent", "off"],
        "manufacturer": ["manufacturerName"],
        "product_url": ["productUrl", "deeplink"],
    })
