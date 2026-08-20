# Collectors — MedGuard

One row per pharmacy, filled in as each collector is created via Bright Data CLI + Claude Code.
Fill this in as you go — do not batch it at the end, it's the source of truth for Phase 2's adapters.

| Pharmacy | Collector ID (`c_xxxxx`) | Created | Self-healing confirmed? | SKUs returning data / 15+ target | Notes |
|---|---|---|---|---|---|
| 1mg | | | ☐ | | |
| PharmEasy | | | ☐ | | |
| Netmeds | | | ☐ | | |
| Apollo Pharmacy | | | ☐ | | |

## Field schema (target — same 9 fields across all 4 collectors)
`medicine_name, generic_name, brand, pack_size, price, mrp, discount_percent, stock_status, manufacturer, product_url`

## Per-pharmacy field mapping notes
Fill in as quirks are discovered (e.g. "Netmeds calls pack_size 'packaging'", "Apollo doesn't expose mrp separately, only discount_percent").

### 1mg
- Adapter: `backend/app/adapters/onemg.py`
- Expects canonical field names; strips `₹` from price/mrp; stock phrases like "In Stock"

### PharmEasy
- Adapter: `backend/app/adapters/pharmeasy.py`
- Aliases: `product_name`, `salePrice`, `isAvailable` (bool), `packSize`, `manufacturerName`, `productUrl`

### Netmeds
- Adapter: `backend/app/adapters/netmeds.py`
- Aliases: `name`, `composition`, `final_price` (`Rs.` prefix), `product_pack`, `stock`

### Apollo Pharmacy
- Adapter: `backend/app/adapters/apollo.py`
- Aliases: `productName`, `specialPrice` (selling) vs `price` (MRP), `inStock` (bool), `packSize`

## Self-healing confirmation
Per Bright Data docs — note here whether self-healing was default-on or required an explicit toggle, and paste the config screenshot reference / doc link used to confirm.
-
