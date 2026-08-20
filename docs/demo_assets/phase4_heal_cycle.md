# Phase 4 — Self-heal proof cycle

Captured: 2026-08-16

## What this proves

Full **break → detect → heal → re-verify** loop on the Guardian side (implementation plan option 3).  
Live Scraper Studio `refactor_template` fires when `BRIGHTDATA_COLLECTOR_IDS` is set; without collector IDs the heal is **simulated** but still logged to `healing_events` and followed by a clean re-ingest.

## Command

```bash
cd backend && source .venv/bin/activate
python -m app.self_heal --demo
# or: python -m app.ingest --inject-anomaly --self-heal
```

## Cycle log (abridged)

| Step | Result |
|------|--------|
| 1. Break | `ingest --inject-anomaly` → R2 `price ≤ 0: -1.0` on **1mg** |
| 2. Detect | Guardian: `{'R2': 1, 'R5': 1, 'R4': 3}` — health 1mg=82 |
| 3. Heal | `healing_events` row: `triggered_by_rule=R2`, `outcome=simulated`, collector `fixture:1mg` |
| 4. Re-verify | Re-ingest 1mg only → **0** R2 violations, `cleared=true` |

## `healing_events` row

```
collector_id:       fixture:1mg
triggered_by_rule:  R2
selector_before:    broken:R2:price ≤ 0: -1.0
selector_after:     restored:1mg:guardian-triggered-reingest
outcome:            simulated
```

## Artifacts

- `phase4_heal_cycle.log` — terminal capture of the demo run
- `phase4_heal_cycle.typescript` — raw `script(1)` recording
- Screen / Loom video for judges: record over the same `--demo` command once collectors exist (pair with live `brightdata scraper heal`)

## Live Studio heal (when Phase 1 IDs exist)

Set in `.env`:

```
BRIGHTDATA_COLLECTOR_IDS=c_xxx,c_yyy,c_zzz,c_www
```

Then the same `--demo` / `--self-heal` path calls:

1. `POST /dca/collectors/{id}/refactor_template`
2. poll `.../refactor_template/progress`
3. `POST .../resume_automation_job` (`auto_approve`)
4. re-ingest + re-run rules
