#!/usr/bin/env python3
"""DCI-123: the seeded detector tables of ``PhysicsCDU/spec_leak.md``.

For each detector (A pressure only, B coolant mid-point, C mid-point and gas
temperature, D calibrated split and gas temperature):

* the residual's standard deviation over a leak-free year;
* the threshold h: the median of eight seeded leak-free years' maxima of
  the statistic D (about one false alarm in 1.4 years);
* the minimum detectable rate, h / 810 min;
* detection delays for leaks of 0.2, 1.4, 5.6 and 22.5 mL/min (starting rate
  at 2.0 bar(g)), each started at a seeded random minute of day 4, over 20
  seeds: median and worst, in hours (a leak not flagged within 14 days
  counts as 336 h).

Twice: with the truth built on exactly the detectors' model ("ideal", the
spec's table), and with hose compliance, a 35 s transit lag, pressure-sensor
drift and post-fill degassing added to the truth ("realistic").

    PhysicsCDU/backend/.venv/bin/python PhysicsCDU/scripts/cdu_leak_tables.py --write
    PhysicsCDU/backend/.venv/bin/python PhysicsCDU/scripts/cdu_leak_tables.py   # print only

``--write`` stores ``backend/tests/leak_tables.json`` and both modes' thresholds
in ``backend/app/inventory.py``. About ten minutes.
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path[:0] = [str(BACKEND), str(BACKEND.parents[1])]

from app import inventory as I  # noqa: E402

YEAR_MIN = 365 * I.MIN_PER_DAY
YEAR_SEEDS = range(1, 9)
LEAK_SEEDS = range(101, 121)
RATES = (0.2, 1.4, 5.6, 22.5)
CAP_MIN = 14 * I.MIN_PER_DAY
OUT = BACKEND / "tests" / "leak_tables.json"


def year_stats(seed: int, realistic: bool) -> tuple[list[float], list[float]]:
    run = I.simulate(seed, YEAR_MIN, realistic=realistic, keep=True)
    after = I.COMMISSIONING_MIN if realistic else 0
    maxima = [max(v for v in st[after:] if v is not None) for st in run.stats]
    sig = [statistics.pstdev([s.estimates[k] for s in run.samples])
           for k in range(len(I.DETECTORS))]
    return maxima, sig


def leak_start(seed: int) -> int:
    return 3 * I.MIN_PER_DAY + int(I.Rng(seed + 31337).uniform() * I.MIN_PER_DAY)


def delays(rate: float, thresholds: list[float], realistic: bool) -> list[list[float]]:
    out: list[list[float]] = [[] for _ in I.DETECTORS]
    for seed in LEAK_SEEDS:
        start = leak_start(seed)
        run = I.simulate(seed, start + CAP_MIN, rate, start, realistic, keep=False)
        for k, st in enumerate(run.stats):
            at = I.first_alarm(st, thresholds[k], start)
            out[k].append(CAP_MIN / 60.0 if at is None else (at - start) / 60.0)
    return out


def table(realistic: bool) -> dict:
    maxima, sigmas = [], []
    for seed in YEAR_SEEDS:
        m, s = year_stats(seed, realistic)
        maxima.append(m)
        sigmas.append(s)
        print(f"  year {seed} done", file=sys.stderr)
    rows = []
    hs = [statistics.median(m[k] for m in maxima) for k in range(len(I.DETECTORS))]
    per_rate = {r: delays(r, hs, realistic) for r in RATES}
    for k, d in enumerate(I.DETECTORS):
        rows.append({
            "detector": d.id, "label": d.label,
            "sigma_ml": round(1000 * statistics.mean(s[k] for s in sigmas), 1),
            "threshold_ml": round(1000 * hs[k], 2),
            "min_rate_ml_min": round(I.min_detectable_ml_min(hs[k]), 4),
            "delays_h": {str(r): {"median": round(statistics.median(per_rate[r][k]), 2),
                                  "worst": round(max(per_rate[r][k]), 2)}
                         for r in RATES},
        })
    return {"rows": rows, "thresholds_l": {d.id: hs[k] for k, d in enumerate(I.DETECTORS)}}


def main() -> int:
    data = {"ideal": table(False), "realistic": table(True),
            "f_hat_example": I.calibrate(1 + 1000003)}
    text = json.dumps(data, indent=1) + "\n"
    print(text)
    if "--write" in sys.argv:
        OUT.write_text(text)
        src = (BACKEND / "app" / "inventory.py").read_text()
        for name, mode in (("THRESHOLDS_L", "ideal"), ("THRESHOLDS_REALISTIC_L", "realistic")):
            th = ", ".join(f'"{k}": {v!r}' for k, v in data[mode]["thresholds_l"].items())
            src = re.sub(name + r": dict\[str, float\] = \{[^}]*\}",
                         name + ": dict[str, float] = {" + th + "}", src)
        (BACKEND / "app" / "inventory.py").write_text(src)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
