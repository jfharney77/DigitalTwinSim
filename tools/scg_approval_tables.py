#!/usr/bin/env python3
"""The DCI-229 table: the wait for approval by who can answer, sampled.

    DellSecureConnectGateway/backend/.venv/bin/python tools/scg_approval_tables.py

200,000 requests at seed 229, arriving evenly over the week, each with an
exponential reply whose clock runs only during coverage. The twin serves the
same distribution computed without sampling (``app/coverage.py``); this prints
the two side by side. The coverage presets and the arrival pattern are
estimates; the 18-minute reply is the twin's illustrative figure.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED, REQUESTS = 229, 200_000


def sampled(coverage, mean_reply: float, n: int, seed: int,
            arrivals: str = "any-hour") -> dict[str, float]:
    from app.coverage import arrival_spans, wait_minutes

    rng = random.Random(seed)
    spans = arrival_spans(arrivals)
    total = sum(b - a for a, b in spans)
    waits = []
    for _ in range(n):
        x = rng.random() * total
        for a, b in spans:
            if x < b - a:
                break
            x -= b - a
        waits.append(wait_minutes(a + x, coverage, rng.expovariate(1 / mean_reply)))
    waits.sort()
    return {
        "mean_min": sum(waits) / n,
        "median_min": waits[n // 2],
        "p90_min": waits[int(n * 0.9)],
        "within_30": sum(w <= 30 for w in waits) / n,
    }


def main() -> None:
    sys.path[:0] = [str(ROOT / "DellSecureConnectGateway" / "backend"), str(ROOT)]
    from app import coverage as cov

    print(f"{'who can approve':<52}{'mean':>12}{'median':>12}{'p90':>12}{'<=30 min':>14}")
    print("(minutes; sampled / computed)")
    for cid, reply, label in cov.TABLE_ROWS:
        s = sampled(cov.COVERAGES[cid], reply, REQUESTS, SEED)
        e = cov.exact_distribution(cid, reply)
        print(f"{label:<52}"
              f"{s['mean_min']:>6.0f}/{e.mean_min:<5.0f}"
              f"{s['median_min']:>6.0f}/{e.median_min:<5.0f}"
              f"{s['p90_min']:>6.0f}/{e.p90_min:<5.0f}"
              f"{100 * s['within_30']:>7.1f}/{100 * e.within_30:<6.1f}%")


if __name__ == "__main__":
    main()
