"""Seeded discrete-event check of the closed forms in ``app/ttl.py``. Not
collected by pytest (it takes about ten seconds); run it by hand:

    cd DellFortZero/backend && .venv/bin/python -m tests.check_ttl

Exposure draws theft times uniformly over a grant's life. The engine check is
a FIFO queue with Poisson arrivals (the limit of many independent sessions)
and exponential service. Every figure must be within 2% of the closed form.
Result on 12 December 2026: largest error 0.16%.
"""

from __future__ import annotations

import random
import sys

from app.ttl import TtlInputs, table


def exposure(rng: random.Random, ttl: float, d: float | None, n: int) -> float:
    total = 0.0
    for _ in range(n):
        left = rng.uniform(0, ttl)
        total += left if d is None else min(left, d)
    return total / n


def mean_sojourn(rng: random.Random, lam: float, mu: float, n: int) -> float:
    arrive = free = total = 0.0
    for _ in range(n):
        arrive += rng.expovariate(lam)
        free = max(free, arrive) + rng.expovariate(mu)
        total += free - arrive
    return total / n


def main() -> int:
    inp = TtlInputs()
    worst = 0.0
    for r in table(inp):
        rng = random.Random(175)
        pairs = [
            (exposure(rng, r.ttl_s, None, 400_000), r.exposure_no_push_s),
            (exposure(rng, r.ttl_s, inp.detect_delay_s, 400_000), r.exposure_push_s),
        ]
        if r.mean_decision_s is not None:
            pairs.append(
                (mean_sojourn(rng, r.decisions_per_s, inp.engine_rate, 4_000_000), r.mean_decision_s)
            )
        errors = [abs(got - want) / want for got, want in pairs]
        worst = max(worst, *errors)
        print(f"T={r.ttl_s:g}: " + ", ".join(f"{e:.2%}" for e in errors))
    print(f"largest error {worst:.2%}")
    return 0 if worst <= 0.02 else 1


if __name__ == "__main__":
    sys.exit(main())
