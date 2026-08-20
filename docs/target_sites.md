# Target Pharmacy Sites — MedGuard

Status: **base domains confirmed via search — public listing/search page URLs below still need a manual, logged-out browser check per Phase 0's verification requirement (price + stock visible with no login).**

| Pharmacy | Base domain | Candidate public search URL pattern | Login wall on search results? (confirm manually) |
|---|---|---|---|
| 1mg (Tata 1mg) | 1mg.com | `https://www.1mg.com/search/all?name={medicine}` | ☐ |
| PharmEasy | pharmeasy.in | `https://pharmeasy.in/search/all?name={medicine}` | ☐ |
| Netmeds | netmeds.com | `https://www.netmeds.com/catalogsearch/result?q={medicine}` | ☐ |
| Apollo Pharmacy | apollopharmacy.in | `https://www.apollopharmacy.in/search-medicine/{medicine}` | ☐ |

## How to confirm (do this before Phase 1, ~10 min)
For each row: open the URL pattern in a private/incognito browser tab with one medicine from `medicine_list.md` substituted in, and check:
1. Product results load without a login/OTP prompt.
2. Price is visible on the results page (or one click into the product page, still logged out).
3. Stock status (in stock / out of stock / notify me) is visible somewhere on the page.
4. Note the *actual* URL that loads (sites sometimes redirect the pattern above to something slightly different — capture the real one here).

If a site fails any of these, either find an alternate public page (e.g. a category page instead of search) or drop it and promote a 5th backup pharmacy (Truemeds, MedPlus Mart, and Practo are reasonable backups per current market scan).

## Notes for collector building (Phase 1)
- All 4 are React/Next-style SPAs with client-side rendering — Scraper Studio's self-healing matters more here than on static HTML sites, since selectors will drift with frontend deploys, not just markup tweaks.
- Currency is always ₹ (INR) — Phase 2's normalization step needs to strip the symbol, not convert currency.
- Expect price to sometimes render as a range or "starting from" on search-result cards — capture the actual per-pack price from the product page where possible, not just the card.
