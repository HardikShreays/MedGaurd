# Phase 1 — Collector Creation Prompts

Since your Bright Data CLI is authenticated, you'll run these yourself. Each file in this folder
(`1mg.md`, `pharmeasy.md`, `netmeds.md`, `apollo.md`) is a ready-to-paste prompt for Claude Code's
Bright Data coding-agent workflow — it describes the target page and fields in plain language,
which is what Scraper Studio's AI Agent wants.

## Steps per pharmacy (repeat 4x)

1. Confirm the real search/listing URL from `docs/target_sites.md` (after your manual browser check).
2. Open Claude Code in this repo, with the Bright Data CLI/MCP tools available.
3. Paste the contents of that pharmacy's prompt file (e.g. `1mg.md`), swapping in the confirmed URL.
4. Let Claude Code + the CLI create the collector. It'll return a collector ID like `c_xxxxx`.
5. Run the collector against the SKU list in `docs/medicine_list.md`.
6. Pull the raw JSON output. Use `scrapers/fetch_collector_output.py` (needs `BRIGHTDATA_API_KEY`
   and the collector ID in your `.env`) or the CLI's own output command — either way, save a sample
   to `docs/sample_output/{pharmacy}.json`.
7. Eyeball the JSON: are all 9 fields present (even if null)? Is `price` numeric or a formatted
   string? Record both in `docs/collectors.md`.
8. Check Scraper Studio's settings/docs for how self-healing is toggled (or confirm it's default-on)
   and note that in `docs/collectors.md` too.
9. Fill in the collector ID and field-mapping quirks in `docs/collectors.md` before moving to the
   next pharmacy.

## After all 4 are done
Verification checklist (from the implementation plan, Phase 1):
- [ ] All 4 collectors return non-empty JSON for at least 10 of the 15+ locked medicines
- [ ] Every record has the 9 target fields present (even if null) — nothing silently dropped
- [ ] Price fields are documented as numeric vs. formatted-string per pharmacy
- [ ] Self-healing confirmed active per docs, noted in `collectors.md`

Only once all four boxes are checked should Phase 2 (backend ingestion) start.
