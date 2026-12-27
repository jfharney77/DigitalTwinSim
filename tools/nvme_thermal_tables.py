#!/usr/bin/env python3
"""Recompute the DCI-178 tables without importing ``twinkit.nvme_thermal``.

    python3 tools/nvme_thermal_tables.py

A second implementation on purpose, with its own method at every step: the
processors' airflow by regula falsi (Illinois) instead of bisection on the
flow's temperature, the crossover by bisection on drive **power** of
``q_drive - q_cpu`` (the spec's own method) instead of on flow along the
drives' curve, and the fixed point by iterating the two closed forms.
``twinkit/tests/test_nvme_thermal.py`` holds the two to each other.

Every constant below is an estimate except the properties of air.
"""

from __future__ import annotations

N, P_IDLE, P_MAX, T_TH = 40, 5.0, 20.0, 75.0
R0, Q0, EXP, ETA = 1.6, 3.0, 0.8, 0.85
Q_REF, P_REF = 150.0, 180.0
P_CPU, TJ_MAX, R_H0, QH0, ETA_C = 500.0, 95.0, 0.10, 30.0, 0.8

#: Kelvin of rise per watt at one CFM.
K = 1.0 / (1.16 * 1007.0 * 4.719e-4)


def q_drive(p: float, t_amb: float, n: float = EXP) -> float:
    return N * Q0 * (p * R0 / (T_TH - t_amb)) ** (1.0 / n) / ETA


def junction_excess(q: float, p: float, t_amb: float, n: float = EXP) -> float:
    return t_amb + K * N * p / q + P_CPU * R_H0 * (QH0 / (ETA_C * q / 2.0)) ** n - TJ_MAX


def q_cpu(p: float, t_amb: float, n: float = EXP) -> float:
    a, b = 10.0, 1000.0
    fa, fb = junction_excess(a, p, t_amb, n), junction_excess(b, p, t_amb, n)
    assert fa > 0 > fb
    side = 0
    c = a
    for _ in range(200):
        c = (a * fb - b * fa) / (fb - fa)
        fc = junction_excess(c, p, t_amb, n)
        if abs(fc) < 1e-11:
            break
        if fc > 0:
            a, fa = c, fc
            if side == -1:
                fb /= 2.0
            side = -1
        else:
            b, fb = c, fc
            if side == 1:
                fa /= 2.0
            side = 1
    return c


def fan_w(q: float) -> float:
    return P_REF * (q / Q_REF) ** 3


def crossover(t_amb: float, n: float = EXP) -> float:
    lo, hi = P_IDLE, P_MAX
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if q_drive(mid, t_amb, n) < q_cpu(mid, t_amb, n):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def fixed_point(t_amb: float, n: float = EXP) -> tuple[float, int]:
    """Iterate from full demand; return the drive power and the steps taken."""
    p = P_MAX
    for step in range(1, 1000):
        q = q_cpu(p, t_amb, n)
        allowed = min(P_MAX, (T_TH - t_amb) / R0 * (ETA * q / N / Q0) ** n)
        if abs(allowed - p) < 1e-9:
            return allowed, step
        p = allowed
    raise RuntimeError("did not settle")


def row(t_amb: float, p: float) -> dict[str, float | str]:
    qd, qc = q_drive(p, t_amb), q_cpu(p, t_amb)
    q = max(qd, qc)
    return {
        "ambient": t_amb, "drive_w": p, "q_drives": qd, "q_processors": qc,
        "q_set": q, "fan_w": fan_w(q),
        "binds": "drives" if qd > qc else "processors",
        "preheat_k": K * N * p / q,
    }


def table() -> list[dict[str, float | str]]:
    return [row(t, p) for t in (25.0, 35.0) for p in (5.0, 10.0, 20.0)]


def main() -> None:
    print("ambient  drive W  Q drives  Q procs  Q set   fan W  binds       preheat")
    for r in table():
        print(f"{r['ambient']:>4.0f} C  {r['drive_w']:>6.0f}  {r['q_drives']:>8.1f}  "
              f"{r['q_processors']:>7.1f}  {r['q_set']:>5.1f}  {r['fan_w']:>6.1f}  "
              f"{r['binds']:<10}  {r['preheat_k']:>5.1f} K")
    for t in (25.0, 35.0):
        p = crossover(t)
        fp, steps = fixed_point(t)
        print(f"{t:.0f} C: crossover {p:.2f} W at {q_cpu(p, t):.1f} CFM; "
              f"fixed point {fp:.2f} W in {steps} steps, fans {fan_w(q_cpu(fp, t)):.1f} W, "
              f"f {(fp - P_IDLE) / (P_MAX - P_IDLE):.3f}, preheat {K * N * fp / q_cpu(fp, t):.1f} K")
    for n in (0.8, 0.5):
        ratio = fan_w(q_drive(20.0, 35.0, n)) / fan_w(q_drive(20.0, 25.0, n))
        print(f"n = {n}: unthrottled drive fan watts, 35 C over 25 C = {ratio:.2f} (power 3/n = {3 / n:.2f})")


if __name__ == "__main__":
    main()
