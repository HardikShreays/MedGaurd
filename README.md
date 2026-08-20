# MedGuard

Self-healing medicine price & availability tracker across Indian online pharmacies.
Built for **Into the Scrape-Verse** (WeMakeDevs × Bright Data), Aug 17–23, 2026.

Status: **Phase 7** — watchlist + Discord/Slack alerts after each ingest.

## Repo layout
```
medguard/
├── backend/          # FastAPI app (Phase 2+)
│   └── app/
│       └── adapters/ # per-pharmacy normalization adapters (Phase 2)
├── frontend/          # Next.js dashboard (Phase 6)
├── scrapers/          # helper scripts around the Bright Data collectors
└── docs/
    ├── medicine_list.md              # locked SKU list
    ├── target_sites.md               # confirmed public pharmacy URLs
    ├── collectors.md                 # collector IDs, field mappings, self-heal status
    ├── phase1_collector_prompts/     # ready-to-paste prompts for Claude Code + Bright Data CLI
    ├── sample_output/                # one raw JSON sample per pharmacy collector
    └── demo_assets/                  # Phase 4 break→heal→re-verify proof
```

## Setup
1. Copy `.env.example` to `.env`. `BRIGHTDATA_API_KEY` is optional if `brightdata login` already succeeded.
2. Backend:
   ```bash
   cd backend
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   python fixtures/build.py          # collector-shaped samples (until Phase 1 IDs exist)
   python -m app.ingest
   python -m app.self_heal --demo    # Phase 4: break → detect → heal → re-verify
   python -m app.scheduler --seed 10 # Phase 5: ≥10 runs with score variation
   python tests/test_rules.py && python tests/test_self_heal.py && python tests/test_phase5.py && python tests/test_phase7.py
   python -m app.alerts --force     # fire demo Metformin watch against latest run
   # python -m app.alerts --test    # ping Discord once DISCORD_WEBHOOK_URL is set
   uvicorn app.main:app --reload --port 8000
   # scheduler runs inside uvicorn every MEDGUARD_SCHEDULE_HOURS (default 4).
   # dedicated process: python -m app.scheduler  (set MEDGUARD_SCHEDULE=0 on the API)
   ```
3. Frontend (API on :8000):
   ```bash
   cd frontend
   npm install
   npm run dev                       # http://localhost:3000  (proxies /api → :8000)
   ```
4. Follow `docs/phase1_collector_prompts/README.md` to create the 4 pharmacy collectors, then put IDs in `BRIGHTDATA_COLLECTOR_IDS`. With real IDs, `--self-heal` calls Scraper Studio `refactor_template` instead of simulating.

Endpoints: `GET /api/records/latest`, `GET /api/medicines`, `GET /api/medicines/{id}/history`, `GET /api/violations/latest`, `GET /api/healing/events`, `GET /api/health/collectors`, `GET /api/health/timeline`, `GET|POST /api/watchlist`, `DELETE /api/watchlist/{id}`, `GET /api/alerts`, `POST /api/alerts/check`, `POST /api/alerts/test`.

Dashboard: compare `/`, health `/health`, healing timeline `/timeline`, price history `/history`, watchlist `/watchlist`.

## Progress
- [x] Phase 0 — repo scaffolded, medicine list drafted, target sites drafted
- [ ] Phase 1 — collectors created and verified (see `docs/phase1_collector_prompts/`)
- [x] Phase 2 — backend ingestion + unified schema
- [x] Phase 3 — Guardian rule engine (R1–R5) + health scores
- [x] Phase 4 — self-heal loop + proof (`docs/demo_assets/phase4_heal_cycle.md`)
- [x] Phase 5 — scheduling + health scoring (`/api/health/collectors`, `/api/health/timeline`)
- [x] Phase 6 — frontend dashboard (compare, health, timeline, history)
- [x] Phase 7 — watchlist + Discord/Slack alerts
- [ ] Phase 8 — demo + submission

Full plan: see the implementation plan doc shared with this repo.
