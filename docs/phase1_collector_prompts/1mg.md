Create a Bright Data Scraper Studio collector for Tata 1mg (1mg.com), a public medicine
search/listing page — no login required.

Target URL pattern: https://www.1mg.com/search/all?name={medicine} (confirm the exact live URL
in docs/target_sites.md first — 1mg sometimes redirects this pattern).

I need one record per medicine product listed on the search results, with these fields:
- medicine_name — the full product title as shown (e.g. "Glycomet 500mg Tablet 20's")
- generic_name — the generic/salt name if shown on the page (may need the product detail page, not
  just the search card)
- brand — the brand name (e.g. "Glycomet"), separate from the generic name
- pack_size — the pack/strip size and count (e.g. "20 tablets", "10ml vial")
- price — the current selling price, numeric if possible; if the site bakes in a ₹ symbol, keep it
  as shown and I'll normalize later, but tell me which format you're returning
- mrp — the maximum retail / list price shown (often struck through next to the discounted price)
- discount_percent — the percentage off, if shown
- stock_status — whether the item is available to add to cart, out of stock, or shows a "notify me"
  / restock indicator
- manufacturer — the manufacturer/company name if shown
- product_url — the direct link to that product's page

Please make sure every field is captured even when empty (return null, don't drop the key), since
downstream code expects a consistent schema across pharmacies. Also confirm whether self-healing
is enabled by default for this collector or if I need to turn it on — point me to where that's
configured.

Run it against this medicine list (search each of these; category-page scraping is fine too if it
covers more of the list per run): [paste the confirmed medicine names from docs/medicine_list.md]
