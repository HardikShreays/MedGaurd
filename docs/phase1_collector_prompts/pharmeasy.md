Create a Bright Data Scraper Studio collector for PharmEasy (pharmeasy.in), a public medicine
search/listing page — no login required.

Target URL pattern: https://pharmeasy.in/search/all?name={medicine} (confirm the exact live URL in
docs/target_sites.md first).

I need one record per medicine product listed on the search results, with these fields:
- medicine_name — the full product title as shown
- generic_name — the generic/salt name if shown (may require the product detail page)
- brand — the brand name, separate from the generic name
- pack_size — the pack/strip size and count
- price — the current selling price, numeric if possible; tell me the exact format returned
  (e.g. whether the ₹ symbol is included)
- mrp — the maximum retail / list price shown before discount
- discount_percent — the percentage off, if shown (PharmEasy often shows a flat "20% off" banner —
  I want the per-item discount if it differs from the site-wide banner, not the banner text itself)
- stock_status — available / out of stock / notify-me indicator
- manufacturer — the manufacturer/company name if shown
- product_url — the direct link to that product's page

Please make sure every field is captured even when empty (return null, don't drop the key), since
downstream code expects a consistent schema across pharmacies. Also confirm whether self-healing
is enabled by default for this collector or if I need to turn it on — point me to where that's
configured.

Run it against this medicine list (search each of these; category-page scraping is fine too if it
covers more of the list per run): [paste the confirmed medicine names from docs/medicine_list.md]
