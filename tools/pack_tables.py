#!/usr/bin/env python3
"""DCI-363, second implementation: the PERC H975i energy pack's life, recomputed.

Shares no code with ``DellPERC13/backend/app/pack.py`` and takes a different
road to every number, so an error in one is unlikely to be copied into the
other:

* usable energy: the backend uses a closed form in the converter's input
  voltage; this file integrates dV/dt = -I/C in time with classical
  Runge-Kutta and stops at the cut-off by bisection on the last step;
* a fixed charge voltage's life: the backend steps a calendar one learn
  cycle at a time; this file finds the fade at which the energy crosses the
  line by bisection and divides by the ageing rate;
* the just-enough policy's life: the backend steps the calendar; this file
  treats the learn cycle as continuous and integrates
  dt = tau_eol / AF(T, V*(f)) df over the fade by Simpson's rule.

So the two agree only as far as the backend's learn cycle (24 hours, from
Dell's guide) is close to a continuous one: within a day on the fixed columns
and within 0.015 year on the just-enough column (the backend's pack ages a
day at each voltage before it is re-measured), plus the two-decimal rounding
of the served figures. ``DellPERC13/backend/tests/test_pack.py`` compares
them.

Every constant here is an estimate (Dell's guide gives no capacity, cell
count, charge voltage or save time for the H975i); see
``DellPERC13/spec_pack_ageing.md``.

    python3 tools/pack_tables.py            # the tables in spec_pack_ageing.md
    python3 tools/pack_tables.py --json     # the same, for the test
"""

from __future__ import annotations

import argparse
import json
from math import sqrt

# Typed here on purpose (the test checks them against the backend).
CELLS = 2
C0 = 150.0  # F per cell
ESR0 = 0.014  # ohm per cell
V_RATED = 2.7  # V per cell
V_MIN_STACK = 2.0  # V at the converter's input
ETA = 0.90
P_OUT = 15.0  # W the save draws
ARM_J = 384.0  # 1.25 x (15 W x 8192 MB / 400 MB/s)
TAU_EOL_H = 1500.0
T_REF = 65.0
T_ROOM = 25.0
ROOM_LIFE_H = 87_600.0
DV_DOUBLE = 0.2
FADE_AT_EOL = 0.2
HOURS_PER_YEAR = 8760.0
V_FLOOR = 1.0  # per cell: 2 V a stack is the converter's cut-off


def log2(x: float) -> float:
    # math.log2 would do; written out so the calibration is visible.
    from math import log

    return log(x) / log(2.0)


DT_DOUBLE = (T_REF - T_ROOM) / log2(ROOM_LIFE_H / TAU_EOL_H)


def current(v: float, r_s: float, p_in: float) -> float | None:
    """Stack current at open-circuit voltage ``v`` for constant power into
    the converter, the smaller root of (v - i r) i = p. None when the stack
    cannot supply the power at all."""
    disc = v * v - 4.0 * r_s * p_in
    if disc < 0.0:
        return None
    return (v - sqrt(disc)) / (2.0 * r_s) if r_s > 0 else p_in / v


def running(v: float, r_s: float, p_in: float) -> bool:
    i = current(v, r_s, p_in)
    return i is not None and v - i * r_s >= V_MIN_STACK


def usable_j(c_cell: float, r_cell: float, v_cell: float, dt: float = 0.005) -> float:
    """Energy delivered to the load before the converter drops out, by RK4
    on the open-circuit voltage and a bisection inside the last step."""
    c_s = c_cell / CELLS
    r_s = r_cell * CELLS
    p_in = P_OUT / ETA
    v = v_cell * CELLS
    if c_s <= 0 or not running(v, r_s, p_in):
        return 0.0

    def slope(x: float) -> float | None:
        i = current(x, r_s, p_in)
        return None if i is None else -i / c_s

    def step(x: float, h: float) -> float | None:
        k1 = slope(x)
        if k1 is None:
            return None
        k2 = slope(x + 0.5 * h * k1)
        if k2 is None:
            return None
        k3 = slope(x + 0.5 * h * k2)
        if k3 is None:
            return None
        k4 = slope(x + h * k3)
        if k4 is None:
            return None
        return x + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6.0

    t = 0.0
    while True:
        nxt = step(v, dt)
        if nxt is not None and running(nxt, r_s, p_in):
            v, t = nxt, t + dt
            continue
        lo, hi = 0.0, dt
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            trial = step(v, mid)
            if trial is not None and running(trial, r_s, p_in):
                lo = mid
            else:
                hi = mid
        return P_OUT * (t + lo)


def ideal_j(c_cell: float, v_cell: float) -> float:
    """Lemma 1's limit: no resistance."""
    v = v_cell * CELLS
    return ETA * 0.5 * (c_cell / CELLS) * (v * v - V_MIN_STACK**2)


def cap(f: float) -> float:
    return C0 * max(0.0, 1.0 - FADE_AT_EOL * sqrt(f))


def esr(f: float) -> float:
    return ESR0 * (1.0 + f)


def accel(temp_c: float, v_cell: float) -> float:
    return 2.0 ** ((temp_c - T_REF) / DT_DOUBLE) * 2.0 ** ((v_cell - V_RATED) / DV_DOUBLE)


def energy_at(f: float, v_cell: float) -> float:
    return usable_j(cap(f), esr(f), v_cell, dt=0.5)


def least_voltage(f: float, target_j: float) -> float | None:
    """Least per-cell charge with usable energy >= target at fade ``f``;
    None if even the rated voltage falls short."""
    if energy_at(f, V_RATED) < target_j:
        return None
    lo, hi = V_FLOOR, V_RATED
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if energy_at(f, mid) >= target_j:
            hi = mid
        else:
            lo = mid
    return hi


def fade_limit(v_cell: float, target_j: float) -> float:
    """The fade at which a pack charged to ``v_cell`` drops to the target."""
    if energy_at(0.0, v_cell) < target_j:
        return 0.0
    lo, hi = 0.0, 25.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if energy_at(mid, v_cell) >= target_j:
            lo = mid
        else:
            hi = mid
    return lo


def fixed_years(temp_c: float, v_cell: float, target_j: float = ARM_J) -> float:
    return fade_limit(v_cell, target_j) * TAU_EOL_H / accel(temp_c, v_cell) / HOURS_PER_YEAR


def just_enough_curve(guard: float, n: int = 400) -> list[tuple[float, float]]:
    """(fade, least voltage) from new to the fade where it reaches rated."""
    target = ARM_J * (1.0 + guard)
    f_end = fade_limit(V_RATED, target)
    out = []
    for k in range(n + 1):
        f = f_end * k / n
        v = least_voltage(f, target)
        out.append((f, V_RATED if v is None else v))
    return out


def just_enough_years(temp_c: float, guard: float, n: int = 400) -> float:
    """Integral of tau_eol / AF(T, V*(f)) df by Simpson's rule."""
    curve = just_enough_curve(guard, n)
    if curve[-1][0] <= 0.0:
        return 0.0
    h = curve[-1][0] / n
    total = 0.0
    for k, (_f, v) in enumerate(curve):
        w = 1 if k in (0, n) else (4 if k % 2 else 2)
        total += w / accel(temp_c, v)
    return total * h / 3.0 * TAU_EOL_H / HOURS_PER_YEAR


def just_enough_voltage_at(temp_c: float, guard: float, years: list[float], n: int = 400):
    """The charge voltage the policy holds after each number of years."""
    curve = just_enough_curve(guard, n)
    h = curve[-1][0] / n
    t = [0.0]
    for k in range(1, n + 1):
        a = 1.0 / accel(temp_c, curve[k - 1][1])
        b = 1.0 / accel(temp_c, curve[k][1])
        t.append(t[-1] + 0.5 * (a + b) * h * TAU_EOL_H / HOURS_PER_YEAR)
    out = []
    for y in years:
        if y >= t[-1]:
            out.append(None)
            continue
        k = max(i for i in range(n + 1) if t[i] <= y)
        k = min(k, n - 1)
        frac = (y - t[k]) / (t[k + 1] - t[k])
        out.append(curve[k][1] + frac * (curve[k + 1][1] - curve[k][1]))
    return out


def best_fixed(temp_c: float, target_j: float = ARM_J) -> tuple[float, float]:
    """Best fixed voltage on a 0.01 V grid, then refined by golden section."""
    grid = [round(2.0 + 0.01 * k, 2) for k in range(71)]
    best = max(grid, key=lambda v: fixed_years(temp_c, v, target_j))
    lo, hi = max(2.0, best - 0.01), min(V_RATED, best + 0.01)
    g = (sqrt(5.0) - 1.0) / 2.0
    a, b = hi - g * (hi - lo), lo + g * (hi - lo)
    fa, fb = fixed_years(temp_c, a, target_j), fixed_years(temp_c, b, target_j)
    for _ in range(30):
        if fa < fb:
            lo, a, fa = a, b, fb
            b = lo + g * (hi - lo)
            fb = fixed_years(temp_c, b, target_j)
        else:
            hi, b, fb = b, a, fa
            a = hi - g * (hi - lo)
            fa = fixed_years(temp_c, a, target_j)
    v = 0.5 * (lo + hi)
    return v, fixed_years(temp_c, v, target_j)


def break_even_guard(temp_c: float = 40.0) -> float:
    """The guard at which just-enough only ties the best fixed voltage."""
    _v, target = best_fixed(temp_c)
    lo, hi = 0.0, 0.6
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if just_enough_years(temp_c, mid, n=100) >= target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def tables() -> dict:
    temps = [35.0, 40.0, 45.0, 50.0]
    fixed = [2.7, 2.5, 2.3]
    best_v, best_y = best_fixed(40.0)
    new_full = usable_j(C0, ESR0, V_RATED)
    eol = usable_j(cap(1.0), esr(1.0), V_RATED)
    return {
        "tempDoublingC": DT_DOUBLE,
        "usableNewJ": {f"{v:.1f}": usable_j(C0, ESR0, v) for v in (2.7, 2.5, 2.3, 2.1)},
        "idealNewJ": {f"{v:.1f}": ideal_j(C0, v) for v in (2.7, 2.5, 2.3, 2.1)},
        "usableEolJ": eol,
        "eolFraction": eol / new_full,
        "leastVoltNew": {f"{g:.1f}": least_voltage(0.0, ARM_J * (1 + g)) for g in (0.0, 0.1, 0.2, 0.3)},
        "years": {
            f"{t:.0f}": {
                **{f"fixed-{v:.1f}": fixed_years(t, v) for v in fixed},
                "just-enough": just_enough_years(t, 0.1),
            }
            for t in temps
        },
        "guardYears40": {f"{g:.1f}": just_enough_years(40.0, g) for g in (0.0, 0.1, 0.2, 0.3)},
        "bestFixed40": {"volts": best_v, "years": best_y},
        "bestFixedSameGuard40": dict(
            zip(("volts", "years"), best_fixed(40.0, ARM_J * 1.1))
        ),
        "walk40": just_enough_voltage_at(40.0, 0.1, [1.0, 5.0, 10.0]),
        "breakEvenGuard": break_even_guard(40.0),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    t = tables()
    if args.json:
        print(json.dumps(t, indent=1))
        return
    print(f"temperature step that doubles ageing: {t['tempDoublingC']:.3f} C")
    print("\nusable energy, new pack (J): RK4 | no-resistance limit")
    for v, e in t["usableNewJ"].items():
        print(f"  {v} V a cell   {e:7.1f} | {t['idealNewJ'][v]:7.1f}")
    print(f"at end of rated life, full charge: {t['usableEolJ']:.1f} J "
          f"({100 * t['eolFraction']:.1f} % of new)")
    print("\nleast charge voltage for a new pack, by guard:")
    for g, v in t["leastVoltNew"].items():
        print(f"  guard {g}   {v:.3f} V a cell")
    print("\nyears of write-back (continuous learn cycle)")
    print("  pack C   2.7 V   2.5 V   2.3 V   just-enough (10 %)")
    for temp, row in t["years"].items():
        print(f"  {temp:>5}  {row['fixed-2.7']:6.2f}  {row['fixed-2.5']:6.2f}  "
              f"{row['fixed-2.3']:6.2f}  {row['just-enough']:6.2f}")
    print("\njust-enough at 40 C by guard:",
          ", ".join(f"{g}: {y:.2f} y" for g, y in t["guardYears40"].items()))
    b = t["bestFixed40"]
    print(f"best fixed voltage at 40 C: {b['volts']:.3f} V, {b['years']:.2f} years")
    s = t["bestFixedSameGuard40"]
    print(f"best fixed voltage held to the same 10 % guard: {s['volts']:.3f} V, {s['years']:.2f} years")
    print("just-enough charge after 1, 5, 10 years at 40 C:",
          ", ".join("past the end" if v is None else f"{v:.3f} V" for v in t["walk40"]))
    print(f"guard at which just-enough only ties the best fixed voltage: {t['breakEvenGuard']:.3f}")


if __name__ == "__main__":
    main()
