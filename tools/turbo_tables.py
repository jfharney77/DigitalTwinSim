#!/usr/bin/env python3
"""Recompute the DCI-173 tables without importing ``twinkit.turbo``.

An independent forward-Euler integration and the closed forms written out a
second time, so a mistake in the module cannot confirm itself. Every input is
an estimate except PL1 = 125 W and PL2 = 250 W (Intel's base and maximum
turbo power for the Core Ultra 9 285K). See twinkit/spec_turbo.md.

    python3 tools/turbo_tables.py
"""

from math import exp, inf, log

TAU, IDLE, TJ, INLET, RJC = 56.0, 10.0, 105.0, 35.0, 0.15
RAIL_18A = 18 * 12 * 0.90


def r_ha(rating):
    return (TJ - INLET - rating * RJC) / rating


def run(pl1, pl2, rating, c_h, rail=inf, seconds=600.0, dt=0.002):
    """[(t, limiter, watts)] at each change, then the final (watts, Tj)."""
    rha = r_ha(rating)
    avg, th, last, changes = IDLE, INLET + IDLE * rha, None, []
    p = 0.0
    for i in range(int(seconds / dt) + 1):
        budget = pl1 if avg >= pl1 else pl2
        limits = [("turbo", pl2), ("rail", rail), ("budget", budget), ("thermal", (TJ - th) / RJC)]
        p = min(w for _, w in limits)
        name = next(n for n, w in limits if w <= p + 1e-9)
        if name != last:
            changes.append((round(i * dt, 2), name, round(p, 1)))
            last = name
        avg += (p - avg) * dt / TAU
        th += (p - (th - INLET) / rha) * dt / c_h
    return changes, round(p, 1), round(th + p * RJC, 1)


def burst(pb, p0=IDLE, pl1=125.0):
    return TAU * log((pb - p0) / (pb - pl1))


def main():
    print("Turbo length from idle")
    for pb in (250.0, RAIL_18A):
        t = burst(pb)
        print(f"  {pb:6.1f} W  {t:5.2f} s   energy above PL1 {(pb - 125) * t / 1000:.2f} kJ")
    print("Re-arm after a pause (250 W)")
    for gap in (30.0, 60.0):
        avg = IDLE + (125 - IDLE) * exp(-gap / TAU)
        print(f"  {gap:4.0f} s  average {avg:5.1f} W  next burst {burst(250, avg):5.2f} s")
    print("Coolers")
    for label, rating, c_h in (("65 W", 65, 360), ("125 W slim", 125, 550), ("125 W 1U", 125, 450), ("tower 250 W", 250, 1200)):
        print(f"  {label:12s} R_ha {r_ha(rating):.3f} K/W  R_ha*C_h {r_ha(rating) * c_h:5.0f} s")
    print("Boxes: changes of limiter, then watts and junction at 600 s")
    for label, args in (
        ("tower, PL1=PL2=250", (250, 250, 250, 1200)),
        ("tower, 125/250", (125, 250, 250, 1200)),
        ("1U, 125 W cooler", (125, 250, 125, 450)),
        ("slim, 125 W cooler", (125, 250, 125, 550)),
        ("slim, 125 W, one 18 A rail", (125, 250, 125, 550, RAIL_18A)),
        ("slim, 65 W cooler", (125, 250, 65, 360)),
        ("slim, 65 W, one 18 A rail", (125, 250, 65, 360, RAIL_18A)),
    ):
        changes, watts, tj = run(*args)
        print(f"  {label:28s} {changes}  -> {watts} W, {tj} C")
    print("Leakage sensitivity on the 65 W cooler (off in every trace)")
    leak = 15 * exp((TJ - 60) / 40)
    print(f"  leak {leak:.1f} W at {TJ} C, loop gain {(RJC + r_ha(65)) * leak / 40:.2f}, switching {65 - leak:.1f} W")
    print("Clock by the cube law: 125 W {:.2f}, 65 W {:.2f}".format((125 / 250) ** (1 / 3), (65 / 250) ** (1 / 3)))


if __name__ == "__main__":
    main()
