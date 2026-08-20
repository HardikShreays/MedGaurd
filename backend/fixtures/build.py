# Collector-shaped samples so ingest runs before Phase 1 collector IDs exist.
# Live Bright Data output (docs/sample_output/) wins when present.
import json
from pathlib import Path

PRODUCTS = [
    {"medicine_name": "Glycomet 500mg Tablet 20's", "generic_name": "Metformin", "brand": "Glycomet", "pack_size": "20 tablets", "price": 38.7, "mrp": 45.0, "stock": "In Stock", "manufacturer": "USV Ltd", "q": "Glycomet"},
    {"medicine_name": "Glycomet 1gm Tablet 10's", "generic_name": "Metformin", "brand": "Glycomet", "pack_size": "10 tablets", "price": 41.2, "mrp": 52.0, "stock": "In Stock", "manufacturer": "USV Ltd", "q": "Glycomet-1000"},
    {"medicine_name": "Basalog 100IU/ml Injection", "generic_name": "Insulin Glargine", "brand": "Basalog", "pack_size": "3ml vial", "price": 612.0, "mrp": 720.0, "stock": "In Stock", "manufacturer": "Biocon", "q": "Basalog"},
    {"medicine_name": "NovoMix 30 FlexPen", "generic_name": "Insulin Aspart", "brand": "NovoMix", "pack_size": "3ml pen", "price": 745.0, "mrp": 820.0, "stock": "In Stock", "manufacturer": "Novo Nordisk", "q": "NovoMix"},
    {"medicine_name": "Thyronorm 25mcg Tablet 120's", "generic_name": "Levothyroxine", "brand": "Thyronorm", "pack_size": "120 tablets", "price": 178.0, "mrp": 198.0, "stock": "In Stock", "manufacturer": "Abbott", "q": "Thyronorm 25"},
    {"medicine_name": "Thyronorm 50mcg Tablet 120's", "generic_name": "Levothyroxine", "brand": "Thyronorm", "pack_size": "120 tablets", "price": 141.5, "mrp": 188.0, "stock": "In Stock", "manufacturer": "Abbott", "q": "Thyronorm 50"},
    {"medicine_name": "Thyronorm 100mcg Tablet 120's", "generic_name": "Levothyroxine", "brand": "Thyronorm", "pack_size": "120 tablets", "price": 168.0, "mrp": 205.0, "stock": "In Stock", "manufacturer": "Abbott", "q": "Thyronorm 100"},
    {"medicine_name": "Amlong 5mg Tablet 10's", "generic_name": "Amlodipine", "brand": "Amlong", "pack_size": "10 tablets", "price": 32.0, "mrp": 40.0, "stock": "In Stock", "manufacturer": "Micro Labs", "q": "Amlong"},
    {"medicine_name": "Atorva 10mg Tablet 15's", "generic_name": "Atorvastatin", "brand": "Atorva", "pack_size": "15 tablets", "price": 48.2, "mrp": 60.0, "stock": "In Stock", "manufacturer": "Zydus", "q": "Atorva 10"},
    {"medicine_name": "Atorva 20mg Tablet 15's", "generic_name": "Atorvastatin", "brand": "Atorva", "pack_size": "15 tablets", "price": 79.5, "mrp": 99.0, "stock": "Out of Stock", "manufacturer": "Zydus", "q": "Atorva 20"},
    {"medicine_name": "Telma 40mg Tablet 15's", "generic_name": "Telmisartan", "brand": "Telma", "pack_size": "15 tablets", "price": 72.0, "mrp": 90.0, "stock": "In Stock", "manufacturer": "Glenmark", "q": "Telma 40"},
    {"medicine_name": "Telma 80mg Tablet 15's", "generic_name": "Telmisartan", "brand": "Telma", "pack_size": "15 tablets", "price": 95.0, "mrp": 120.0, "stock": "In Stock", "manufacturer": "Glenmark", "q": "Telma 80"},
    {"medicine_name": "Azithral 500mg Tablet 3's", "generic_name": "Azithromycin", "brand": "Azithral", "pack_size": "3 tablets", "price": 71.5, "mrp": 79.5, "stock": "In Stock", "manufacturer": "Alembic", "q": "Azithral"},
    {"medicine_name": "Mox 500mg Capsule 15's", "generic_name": "Amoxicillin", "brand": "Mox", "pack_size": "15 capsules", "price": 82.0, "mrp": 95.0, "stock": "In Stock", "manufacturer": "Ranbaxy", "q": "Mox 500"},
    {"medicine_name": "Augmentin 625 Duo Tablet 10's", "generic_name": "Amoxicillin + Clavulanic Acid", "brand": "Augmentin", "pack_size": "10 tablets", "price": 198.0, "mrp": 230.0, "stock": "In Stock", "manufacturer": "GSK", "q": "Augmentin 625"},
    {"medicine_name": "Volini Pain Relief Spray 60gm", "generic_name": None, "brand": "Volini", "pack_size": "60gm", "price": 245.0, "mrp": 280.0, "stock": "In Stock", "manufacturer": "Sun Pharma", "q": "Volini"},
]

URL = {
    "1mg": "https://www.1mg.com/search/all?name={q}",
    "pharmeasy": "https://pharmeasy.in/search/all?name={q}",
    "netmeds": "https://www.netmeds.com/catalogsearch/result?q={q}",
    "apollo": "https://www.apollopharmacy.in/search-medicine/{q}",
}


def shape(pharmacy: str, p: dict) -> dict:
    url = URL[pharmacy].format(q=p["q"])
    if pharmacy == "1mg":
        return {
            "medicine_name": p["medicine_name"],
            "generic_name": p["generic_name"],
            "brand": p["brand"],
            "pack_size": p["pack_size"],
            "price": f"₹{p['price']}",
            "mrp": f"₹{p['mrp']}",
            "discount_percent": f"{round((p['mrp']-p['price'])/p['mrp']*100)}%",
            "stock_status": p["stock"],
            "manufacturer": p["manufacturer"],
            "product_url": url,
        }
    if pharmacy == "pharmeasy":
        return {
            "product_name": p["medicine_name"],
            "generic_name": p["generic_name"],
            "brand": p["brand"],
            "packSize": p["pack_size"],
            "salePrice": p["price"],
            "mrp": p["mrp"],
            "discountPercent": round((p["mrp"] - p["price"]) / p["mrp"] * 100),
            "isAvailable": p["stock"] == "In Stock",
            "manufacturerName": p["manufacturer"],
            "productUrl": url,
        }
    if pharmacy == "netmeds":
        return {
            "name": p["medicine_name"],
            "composition": p["generic_name"],
            "brand": p["brand"],
            "product_pack": p["pack_size"],
            "final_price": f"Rs. {p['price']}",
            "mrp": f"Rs. {p['mrp']}",
            "stock": p["stock"],
            "manufacturer": p["manufacturer"],
            "url": url,
        }
    return {
        "productName": p["medicine_name"],
        "generic_name": p["generic_name"],
        "brand": p["brand"],
        "packSize": p["pack_size"],
        "specialPrice": p["price"],
        "price": p["mrp"],
        "inStock": p["stock"] == "In Stock",
        "manufacturer": p["manufacturer"],
        "url": url,
    }


if __name__ == "__main__":
    out = Path(__file__).resolve().parent
    for ph in URL:
        (out / f"{ph}.json").write_text(json.dumps([shape(ph, p) for p in PRODUCTS], indent=2) + "\n")
        print("wrote", ph)
