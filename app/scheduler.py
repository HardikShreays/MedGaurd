"""Unattended ingest + guardian + self-heal.

Embedded in the API lifespan, or run as: python -m app.scheduler
ponytail: asyncio/sleep, not APScheduler — cron expressions if we ever need them.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import time

from .ingest import ingest
from .self_heal import run_self_heal

# R4 on identical fixtures never clears; only auto-heal R1/R2 (same as Phase 4 demo)
_HEAL_RULES = frozenset({"R1", "R2"})


def _flag(name: str, default: str = "0") -> bool:
    return os.getenv(name, default).lower() in ("1", "true", "yes", "on")


def schedule_enabled() -> bool:
    return _flag("MEDGUARD_SCHEDULE", "1")


def interval_seconds() -> float:
    if os.getenv("MEDGUARD_SCHEDULE_SECONDS"):
        return float(os.getenv("MEDGUARD_SCHEDULE_SECONDS"))
    return float(os.getenv("MEDGUARD_SCHEDULE_HOURS", "4")) * 3600


def cycle(*, inject_anomaly: bool = False, self_heal: bool = True) -> str:
    run_id = ingest(
        trigger=_flag("MEDGUARD_INGEST_TRIGGER"),
        inject_anomaly=inject_anomaly,
        self_heal=False,
    )
    if self_heal:
        heal = run_self_heal(run_id, rules=_HEAL_RULES)
        n = len(heal.get("heals", []))
        print(f"self_heal: {n} attempts {heal.get('message', '')}")
    return run_id


def run_cycles(
    n: int,
    interval: float = 0.0,
    *,
    inject_every: int = 4,
    heal_on_inject: bool = True,
) -> list[str]:
    """n consecutive cycles. inject_every=4 dips score on 4th, 8th, … (0 = never)."""
    ids: list[str] = []
    for i in range(n):
        if i and interval:
            time.sleep(interval)
        inject = bool(inject_every) and (i + 1) % inject_every == 0
        ids.append(cycle(inject_anomaly=inject, self_heal=inject and heal_on_inject))
        print(f"cycle {i + 1}/{n} run={ids[-1]} inject={inject}")
    return ids


async def schedule_loop() -> None:
    delay = interval_seconds()
    print(f"scheduler: every {delay}s (heal R1/R2)")
    while True:
        await asyncio.sleep(delay)
        try:
            await asyncio.to_thread(cycle)
        except Exception as e:
            print(f"scheduler: cycle failed: {e}")


def main() -> None:
    p = argparse.ArgumentParser(description="MedGuard ingest scheduler")
    p.add_argument("--seed", type=int, metavar="N", help="N cycles with score variation, then exit")
    p.add_argument("--cycles", type=int, help="run N cycles then exit")
    p.add_argument("--interval", type=float, default=0.0, help="seconds between --cycles/--seed")
    args = p.parse_args()
    if args.seed:
        # no heal: keep 10 full 4-pharmacy runs (timeline already has Phase 4 heal events)
        run_cycles(args.seed, args.interval, heal_on_inject=False)
        return
    if args.cycles:
        run_cycles(args.cycles, args.interval, inject_every=0)
        return
    print(f"scheduler loop every {interval_seconds()}s — ctrl-c to stop")
    while True:
        cycle()
        time.sleep(interval_seconds())


if __name__ == "__main__":
    main()
