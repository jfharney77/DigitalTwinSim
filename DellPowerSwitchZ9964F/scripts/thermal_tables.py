#!/usr/bin/env python3
"""Re-compute DCI-158's fan table without ``backend/app/thermal.py``.

A fine grid search over fan speed (step 1e-5), not bisection: for each inlet
temperature and airflow direction, the least speed on the grid at which the
hottest module's case is at or under its limit. Written from the model's
equations alone, so the two can be checked against each other
(``backend/tests/test_thermal.py`` does). Run: ``python3 thermal_tables.py``.
"""

from __future__ import annotations

MAX_W = 4987.0          # Dell, Z9964F-ON maximum
FANS = 800.0            # fan wall at full speed (estimate)
OPTICS = 64 * 25.0      # 64 modules at 25 W (estimate)
PSU = 0.05 * MAX_W      # supply losses (estimate)
ASIC = MAX_W - FANS - OPTICS - PSU
FLOW = 1168.0 * 0.30    # rho c_p V_max, W/K
R1, N, TMAX = 1.0, 0.8, 70.0
STEPS = 100_000


def case(s: float, t_in: float, exhaust: bool, module_w: float = 25.0, n: float = N) -> float:
    t = t_in + module_w * R1 / s ** n
    if exhaust:
        t += (ASIC + PSU) / (FLOW * s) + FANS * s * s / FLOW
    return t


def least_speed(t_in: float, exhaust: bool, **kw) -> float | None:
    for i in range(1, STEPS + 1):
        s = i / STEPS
        if case(s, t_in, exhaust, **kw) <= TMAX:
            return s
    return None


def table(temps=(20, 25, 27, 30, 35, 40, 45)) -> list[dict]:
    rows = []
    for t in temps:
        r = {"t_in": t}
        for name, ex in (("intake", False), ("exhaust", True)):
            s = least_speed(t, ex)
            r[name] = None if s is None else (s, FANS * s ** 3)
        rows.append(r)
    return rows


if __name__ == "__main__":
    print("T_in   intake s, W        exhaust s, W")
    for r in table():
        cells = ["infeasible" if v is None else f"{v[0]:.2f}, {v[1]:.0f}" for v in (r["intake"], r["exhaust"])]
        print(f"{r['t_in']:>4}   {cells[0]:<17}  {cells[1]}")
