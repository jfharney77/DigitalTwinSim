#!/usr/bin/env python3
"""The NvidiaJetsonAGXThor deadline-or-buffer tables, worked independently
(DCI-203).

    python3 tools/thor_chunk_tables.py

Imports nothing from the twin: the stage times and watts are typed here a
second time on purpose, so ``test_chunking.py`` can compare the two. The
synchronous miss rate is printed beside a seeded simulation (seed 203), and
the two cases a single log-normal cannot show are printed too: correlated
misses and rare long stalls.
"""

from __future__ import annotations

import math
import random

PERIOD = 50.0
# ms, W
TICK, SENSE, INGEST = (0.5, 45), (2.0, 55), (1.5, 60)
REASON, ACT = (13.6, 118), (26.3, 112)
CHECK, ACTUATE = (2.0, 62), (1.0, 50)
IDLE_W = 42
OTHER = (TICK, SENSE, INGEST, CHECK, ACTUATE)
W0 = sum(t for t, _ in OTHER)
BEFORE = TICK[0] + SENSE[0] + INGEST[0]
CLOCKS = 1575 / 1386
H = 40


def call(mode: str) -> tuple[float, float]:
    """(ms, mJ) of one model call. Capped and clock-scaled stage times are
    rounded up to a whole microsecond, as the engine does."""
    ms = mj = 0.0
    for t, w in (REASON, ACT):
        us = round(t * 1000)
        if mode == "120w-clock":
            us = math.ceil(us * 1575 / 1386)
        elif mode in ("90w", "70w"):
            cap = int(mode[:2])
            if w > cap:
                us, w = -(-us * w // cap), cap
        ms += us / 1000
        mj += us * w / 1000
    return ms, mj


MODES = ("maxn", "120w-clock", "90w", "70w")


def tail(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2))


def p_exceed(sigma: float, x: float, limit: float) -> float:
    return 1.0 if limit <= 0 else tail(math.log(limit / x) / sigma)


def p_miss(sigma: float, x: float) -> float:
    return p_exceed(sigma, x, PERIOD - W0)


def simulated_miss(sigma: float, x: float, n: int = 200_000, seed: int = 203) -> float:
    rng = random.Random(seed)
    return sum(x * math.exp(sigma * rng.gauss(0, 1)) > PERIOD - W0 for _ in range(n)) / n


def plan(h: int, mode: str, horizon: int = H, spacing: float = PERIOD):
    """None if the plan does not run, else (duty, W, mean age, max age)."""
    x, mj = call(mode)
    if h * spacing <= BEFORE + x or BEFORE + x + CHECK[0] > (horizon - h) * spacing:
        return None
    d = math.ceil((BEFORE + x + CHECK[0]) / spacing - 1e-9)
    idle = h * (spacing - W0) - x
    energy = h * sum(t * w for t, w in OTHER) + mj + idle * IDLE_W
    return (
        x / (h * spacing),
        energy / (h * spacing),
        d * spacing + (h - 1) * spacing / 2,
        d * spacing + (h - 1) * spacing,
    )


def two_state(persistence: float, q: float = 0.1, factor: float = 1.075,
              sigma: float = 0.04, n: int = 400_000, seed: int = 203):
    """Simulated (miss rate, P(two in a row)) under a cool/hot Markov chain."""
    rng = random.Random(seed)
    x = call("maxn")[0]
    hot = rng.random() < q
    prev = False
    misses = pairs = 0
    for _ in range(n):
        if rng.random() >= persistence:  # redraw the state
            hot = rng.random() < q
        m = x * (factor if hot else 1.0) * math.exp(sigma * rng.gauss(0, 1)) > PERIOD - W0
        misses += m
        pairs += m and prev
        prev = m
    return misses / n, pairs / n


def stall_dry_probability(h: int, mode: str, stall_ms: float = 2000.0,
                          rate: float = 0.001, sigma: float = 0.04):
    """A heavier tail: with probability ``rate`` a call takes ``stall_ms``
    longer. Returns P(buffer runs dry) per call."""
    x = call(mode)[0]
    limit = (H - h) * PERIOD - BEFORE - CHECK[0]
    return (1 - rate) * p_exceed(sigma, x, limit) + rate * (x + stall_ms > limit)


def main() -> None:
    print("Synchronous loop, probability of a missed tick (closed form / seed 203)")
    for sigma in (0.02, 0.04, 0.08):
        cells = []
        for mode in MODES[:2]:
            x = call(mode)[0]
            cells.append(f"{mode} {p_miss(sigma, x):.4%} / {simulated_miss(sigma, x):.4%}")
        print(f"  sigma {sigma:.2f}: " + "; ".join(cells))

    print("\nChunked loop, H = 40, one action per 50 ms")
    print("  mode        h    duty       W   mean/max age ms")
    for mode in MODES:
        for h in (1, 2, 4, 8, 16):
            row = plan(h, mode)
            if row is None:
                print(f"  {mode:<11}{h:>2}  does not run")
            else:
                duty, watts, mean, top = row
                print(f"  {mode:<11}{h:>2}  {duty:.3f}  {watts:6.2f}   {mean:.0f} / {top:.0f}")

    print("\nCorrelated misses (10% of ticks hot, 7.5% slower): miss rate, pairs per hour")
    for r in (0.0, 0.9, 0.99):
        p, two = two_state(r)
        print(f"  persistence {r:.2f}: {p:.4f}, {two * 72_000:.0f}")

    print("\nRare 2,000 ms stall on 1 call in 1,000: P(buffer dry) per call")
    for h in (2, 4, 16):
        print(f"  h={h:>2}: " + ", ".join(f"{m} {stall_dry_probability(h, m):.2g}" for m in MODES))


if __name__ == "__main__":
    main()
