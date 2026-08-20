# MedGuard

**Self-healing medicine price and availability tracker** for Indian online pharmacies.

Patients on chronic medications should not have to open four pharmacy apps to find out whether Metformin is in stock and what it costs today. Generic scrapers that could answer that question break the moment a site ships a CSS change. MedGuard treats that breakage as the product: Bright Data Scraper Studio collects the data, a Guardian rule engine catches what self-healing misses, and a closed loop triggers a collector heal, re-ingests, and re-validates.

Built for **[Into the Scrape-Verse](https://wemakedevs.org)** (WeMakeDevs × Bright Data), 17–23 Aug 2026.

| Compare | Health | Timeline | Watchlist |
| --- | --- | --- | --- |
| Price + stock across 1mg, PharmEasy, Netmeds, Apollo | Per-collector score (0–100) with 5-run trend | Run → violation → heal → outcome | Threshold / restock alerts via Discord or Slack |

---

## Problem

- Essential medicines are sold on several Indian marketplaces with different prices, pack sizes, and stock states.
- Public listing pages are SPAs. Selectors drift on frontend deploys, so a one-shot scraper is stale within days.
- A tracker that silently serves a ₹0 price or a three-day-old identical dump is worse than no tracker.

MedGuard is a reliability product that happens to compare medicine prices.

## How Scraper Studio is used

This is not a one-time scrape.

1. **CLI / AI Agent collector creation** — one collector per pharmacy. Fields are described in plain language (`docs/phase1_collector_prompts/`). Target schema: `medicine_name`, `generic_name`, `brand`, `pack_size`, `price`, `mrp`, `discount_percent`, `stock_status`, `manufacturer`, `product_url`.
2. **API ingest** — `ingest.py` pulls the latest collector run (or fixture samples until IDs exist), normalizes each pharmacy through an adapter, fuzzy-matches to a canonical SKU, and writes a `run`.
3. **API-triggered self-heal** — on high-severity Guardian violations (R1 schema, R2 price sanity, R4 staleness), `self_heal.py` calls Scraper Studio `refactor_template`, polls progress, logs `healing_events`, re-ingests the affected pharmacy, and re-runs the rules.

Without `BRIGHTDATA_COLLECTOR_IDS`, heal is simulated so the loop is still demonstrable. With real collector IDs, the same path hits Bright Data.

Proof of the break → detect → heal → re-verify cycle: [`docs/demo_assets/phase4_heal_cycle.md`](docs/demo_assets/phase4_heal_cycle.md).

## Architecture

```mermaid
flowchart LR
  subgraph collect [Bright Data Scraper Studio]
    C1[1mg]
    C2[PharmEasy]
    C3[Netmeds]
    C4[Apollo]
  end

  subgraph api [FastAPI]
    IN[ingest + adapters]
    G[Guardian R1–R5]
    H[health scores]
    SH[self-heal]
    AL[watchlist alerts]
    SCH[scheduler]
  end

  DB[(SQLite / Postgres)]
  UI[Next.js dashboard]
  WH[Discord / Slack]

  C1 & C2 & C3 & C4 --> IN
  IN --> DB
  IN --> G --> H --> DB
  G -->|R1 R2 R4| SH
  SH -->|refactor_template| collect
  SH --> IN
  SCH --> IN
  DB --> UI
  SCH --> AL --> WH
```

**Ingest path:** collector JSON → pharmacy adapter → `MedicineRecord` → canonical matcher → `records` → Guardian → `violations` + `health_scores` → optional heal + re-ingest → watchlist check.

## Guardian rules

| ID | Rule | Severity | What it catches |
| --- | --- | --- | --- |
| **R1** | Schema completeness | high | Required keys missing (null is allowed) |
| **R2** | Price sanity | high | `price ≤ 0`, or outside median ± 3σ of 7-day history |
| **R3** | Stock logic | medium | In stock with no price; out of stock with a live cart signal |
| **R4** | Staleness | high | N identical consecutive run hashes (default 3) |
| **R5** | Cross-pharmacy | low | Same SKU + pack, price variance beyond ±60% of median |

Health score per collector per run: `100 − Σ(severity weights)`, clipped to `[0, 100]`. High / medium / low weigh 15 / 8 / 3.

R1, R2, and R4 trigger a heal. R5 is review-only — a real price gap should not rewrite a scraper.

## Tech stack

| Layer | Choice |
| --- | --- |
| Collection | Bright Data Scraper Studio (CLI + `refactor_template` API) |
| Backend | FastAPI, Pydantic v2, SQLite (Postgres-ready via `DATABASE_URL`) |
| Scheduler | asyncio loop inside uvicorn (every 4h, overridable) |
| Frontend | Next.js 14, TypeScript, Tailwind, Recharts |
| Alerts | Discord or Slack incoming webhook |

Pharmacies: [1mg](https://www.1mg.com), [PharmEasy](https://pharmeasy.in), [Netmeds](https://www.netmeds.com), [Apollo Pharmacy](https://www.apollopharmacy.in). Locked SKU list: [`docs/medicine_list.md`](docs/medicine_list.md).

## Dashboard

| Route | View |
| --- | --- |
| `/` | Search and compare price / stock; cheapest pharmacy highlighted |
| `/health` | Collector health cards + sparkline |
| `/timeline` | Chronological runs, violations, healing events |
| `/history` | Per-medicine, per-pharmacy price chart |
| `/watchlist` | Price-drop and restock watches |

The Next.js app proxies `/api/*` to the FastAPI process (`API_URL`, default `http://127.0.0.1:8000`).

## Quick start

Requires Python 3.11+ and Node 18+.

```bash
cp .env.example .env
```

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python fixtures/build.py          # collector-shaped samples until Phase 1 IDs exist
python -m app.ingest
python -m app.self_heal --demo    # break → detect → heal → re-verify
python -m app.scheduler --seed 10 # ≥10 runs with score variation
python tests/test_rules.py && python tests/test_self_heal.py && python tests/test_phase5.py && python tests/test_phase7.py
uvicorn app.main:app --reload --port 8000
```

Optional:

```bash
python -m app.alerts --force      # fire the demo Metformin watch
python -m app.alerts --test       # ping Discord once DISCORD_WEBHOOK_URL is set
```

The scheduler runs inside uvicorn every `MEDGUARD_SCHEDULE_HOURS` (default 4). Disable with `MEDGUARD_SCHEDULE=0` and run `python -m app.scheduler` as a dedicated process. `MEDGUARD_SCHEDULE_SECONDS` overrides hours for compressed demos.

### Frontend

```bash
cd frontend
npm install
npm run dev                       # http://localhost:3000
```

### Live collectors

Follow [`docs/phase1_collector_prompts/README.md`](docs/phase1_collector_prompts/README.md), then set `BRIGHTDATA_COLLECTOR_IDS` (order: `1mg,pharmeasy,netmeds,apollo`). `BRIGHTDATA_API_KEY` is optional if `brightdata login` already succeeded. With real IDs, `--self-heal` calls Scraper Studio instead of simulating.

## Configuration

See [`.env.example`](.env.example).

| Variable | Purpose |
| --- | --- |
| `BRIGHTDATA_API_KEY` | Scraper Studio API (or CLI login) |
| `BRIGHTDATA_COLLECTOR_IDS` | Comma-separated `c_xxxxx` IDs |
| `DATABASE_URL` | Default `sqlite:///./medguard.db` |
| `MEDGUARD_SCHEDULE` / `_HOURS` / `_SECONDS` | Embedded ingest cadence |
| `DISCORD_WEBHOOK_URL` or `SLACK_WEBHOOK_URL` | Alert delivery |

## API

| Method | Path | Notes |
| --- | --- | --- |
| `GET` | `/api/records/latest` | Normalized records for the newest run |
| `GET` | `/api/medicines` | Canonical SKU catalog |
| `GET` | `/api/medicines/{id}/history` | Price history for one SKU |
| `GET` | `/api/violations/latest` | Guardian hits + health scores |
| `GET` | `/api/healing/events` | Self-heal log |
| `GET` | `/api/health/collectors` | Score + last-5 trend per pharmacy |
| `GET` | `/api/health/timeline` | Ordered runs / violations / heals |
| `GET` `POST` | `/api/watchlist` | List / add watches |
| `DELETE` | `/api/watchlist/{id}` | Deactivate a watch |
| `GET` | `/api/alerts` | Delivered alert log |
| `POST` | `/api/alerts/check` | Evaluate watches against latest run |
| `POST` | `/api/alerts/test` | Send a test webhook |

## Repository layout

```
medguard/
├── backend/                 FastAPI app
│   ├── app/
│   │   ├── adapters/        per-pharmacy normalizers
│   │   ├── ingest.py
│   │   ├── rules.py         Guardian R1–R5
│   │   ├── self_heal.py     Scraper Studio refactor_template loop
│   │   ├── scheduler.py
│   │   └── alerts.py
│   ├── fixtures/            sample collector payloads
│   └── tests/
├── frontend/                Next.js dashboard
├── scrapers/                collector output helpers
└── docs/
    ├── medicine_list.md
    ├── target_sites.md
    ├── collectors.md
    ├── phase1_collector_prompts/
    └── demo_assets/         Phase 4 heal-cycle proof
```

## License

Built as a hackathon submission. Source is provided as-is for judging and local reproduction.
