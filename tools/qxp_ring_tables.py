#!/usr/bin/env python3
"""A second, independent implementation of the micro-ring lock model
(DCI-238), for ``NvidiaQuantumXPhotonics/spec_ring_lock.md``.

It shares no code with the backend and does not use its closed forms:

* the notch is a coupled-mode field amplitude, squared, and its slope is a
  finite difference of that;
* self-heating is a state that relaxes toward the light the ring absorbs,
  and an unlocked ring is walked through temperature in small steps until
  its slope changes sign;
* the package is two lags integrated in time after a power step;
* the lock is an integrator with a clamped heater, integrated in time.

    python3 tools/qxp_ring_tables.py          print the tables as JSON
    python3 tools/qxp_ring_tables.py --text   print them to read

``NvidiaQuantumXPhotonics/backend/tests/test_ring_independent.py`` compares
the two. Standard library only.
"""

from __future__ import annotations

import json
import math
import sys

LATERAL = dict(nm=1310.0, q=2500.0, kappa=54.6, eta=160.0, pmax=8.0, x=0.8,
               bus=11.3, frac=0.84, sense=160.0, fab=100.0)
Z_SHAPED = dict(LATERAL, q=3700.0, eta=73.0, pmax=32.0)
TEXTBOOK = dict(LATERAL, q=5000.0, kappa=60.0, eta=250.0, pmax=10.0,
                x=None, bus=0.0)

LIQUID = dict(step=(3950 - 72 * 9) / 4 * 0.36, paths=((0.010, 0.5), (0.010, 3.0)), base=2.0)
AIR = dict(LIQUID, paths=((0.010, 0.5), (0.050, 60.0)), base=10.0)


# --- the ring, as a field ------------------------------------------------------


def width(r) -> float:
    return r["nm"] / r["q"] * 1000.0


def through(r, gap: float) -> float:
    """Power passing a ring whose resonance is ``gap`` pm red of the laser.
    Coupled-mode amplitude with an 84% deep notch."""
    total = 1.0
    coupling = total * (1 - math.sqrt(1 - 0.84)) / 2  # amplitude depth
    field = 1 - 2 * coupling / complex(total, 2 * gap / width(r))
    return abs(field) ** 2


def gradient(r, gap: float, h: float = 1e-3) -> float:
    """d(power)/d(gap), by central difference."""
    return (through(r, gap + h) - through(r, gap - h)) / (2 * h)


def bias(r) -> float:
    if r["x"] is not None:
        return r["x"] * width(r) / 2
    # The steepest point, found by looking for it.
    w = width(r)
    best = max(range(1, 20000), key=lambda i: gradient(r, i * w / 20000, 1e-2))
    return best * w / 20000


def absorbed_shift(r, gap: float) -> float:
    dark = (1 - through(r, gap)) / (1 - through(r, 0.0))
    return r["bus"] * r["frac"] * r["sense"] * dark


def settle(r, push: float, gap: float) -> float:
    """Relax an unlocked ring with ``push`` pm of outside shift added to its
    bias balance, starting from ``gap``."""
    start = bias(r)
    held = start - absorbed_shift(r, start)
    for _ in range(4000):
        target = held + push + absorbed_shift(r, gap)
        move = 0.12 * (target - gap)
        gap += move
        if abs(move) < 1e-7:
            break
    return gap


def loss_db(r, gap: float) -> float:
    s = gradient(r, gap)
    return math.inf if s <= 0 else 10 * math.log10(gradient(r, bias(r)) / s)


def walk(r, kelvin: float, steps: int = 400) -> float:
    """Follow an unlocked ring from its bias through a temperature change."""
    gap = bias(r)
    for i in range(1, steps + 1):
        gap = settle(r, kelvin * r["kappa"] * i / steps, gap)
        if gap <= 0:
            return gap
    return gap


def flip(r) -> float:
    """Kelvins of cooling at which the slope first changes sign: walk down in
    hundredths, then halve the last step."""
    gap, k, step = bias(r), 0.0, 0.05
    while step > 1e-4:
        trial = settle(r, -(k + step) * r["kappa"], gap)
        if trial <= 0:
            step /= 2
        else:
            gap, k = trial, k + step
    return k


def drift_to_loss(r, db: float, sign: int) -> float:
    gap, k, step = bias(r), 0.0, 0.05
    past_best = False
    while step > 1e-4:
        trial = settle(r, sign * (k + step) * r["kappa"], gap)
        lost = loss_db(r, trial)
        if lost > db:
            step /= 2
            past_best = True
        else:
            gap, k = trial, k + step
    assert past_best
    return k


# --- the package, in time ------------------------------------------------------


def package_run(p, seconds: float, dt: float = 0.002):
    """Temperature after the step, and the steepest ramp seen on the way."""
    parts = [0.0] * len(p["paths"])
    steepest, last = 0.0, 0.0
    for _ in range(round(seconds / dt)):
        # Midpoint rule on each lag.
        for i, (res, tau) in enumerate(p["paths"]):
            goal = p["step"] * res
            mid = parts[i] + dt / 2 * (goal - parts[i]) / tau
            parts[i] += dt * (goal - mid) / tau
        now = sum(parts)
        steepest = max(steepest, (now - last) / dt)
        last = now
    return last, steepest


def package_band(p) -> float:
    longest = max(tau for _, tau in p["paths"])
    return package_run(p, 14 * longest, 0.01)[0] + p["base"]


# --- the lock, in time ----------------------------------------------------------


def lock_run(r, p, hz: float, seconds: float, sign: int, offset: float = 0.0,
             start: float = 0.0, dt: float = 1e-4, heat_tau: float = 2e-3):
    """Integrate one ring, its self-heating and its heater through a power
    step. Returns the worst error in kelvin, the final heater power and gap."""
    goal = bias(r)
    mw0 = mw = r["pmax"] / 2 - offset / r["eta"] - start * r["kappa"] / r["eta"]
    heat0 = heat = absorbed_shift(r, goal)
    parts = [0.0] * len(p["paths"])
    gap, worst = goal, 0.0
    for _ in range(round(seconds / dt)):
        for i, (res, tau) in enumerate(p["paths"]):
            parts[i] += dt * (sign * p["step"] * res - parts[i]) / tau
        heat += dt * (absorbed_shift(r, gap) - heat) / heat_tau
        mw = min(max(mw - dt * 2 * math.pi * hz * (gap - goal) / r["eta"], 0.0), r["pmax"])
        gap = goal + r["kappa"] * sum(parts) + r["eta"] * (mw - mw0) + (heat - heat0)
        worst = max(worst, abs(gap - goal) / r["kappa"])
    return worst, mw, gap


def lanes_at(r, kelvin: float, count: int = 576):
    """(out of range, faded over 1 dB, flipped, worst dB) at one end of a
    band, by clamping each heater and walking what is left."""
    out = faded = gone = 0
    worst = 0.0
    seen: dict[float, float] = {}
    for i in range(count):
        offset = r["fab"] * ((2 * i + 1) / count - 1)
        want = r["pmax"] / 2 - offset / r["eta"] - kelvin * r["kappa"] / r["eta"]
        got = min(max(want, 0.0), r["pmax"])
        if got == want:
            continue
        out += 1
        left = (got - want) * r["eta"] / r["kappa"]
        key = round(left, 6)
        if key not in seen:
            gap = walk(r, left, 40)
            seen[key] = math.inf if gap <= 0 else loss_db(r, gap)
        db = seen[key]
        gone += math.isinf(db)
        faded += db > 1.0
        worst = max(worst, db)
    return out, faded, gone, worst


def tables() -> dict:
    rings = {}
    for name, r in (("lateral", LATERAL), ("z-shaped", Z_SHAPED), ("textbook", TEXTBOOK)):
        rings[name] = dict(
            width=width(r), bias=bias(r), flip=flip(r),
            flip_unheated=flip(dict(r, bus=0.0)),
            cooling_half_db=drift_to_loss(r, 0.5, -1),
            warming_half_db=drift_to_loss(r, 0.5, +1),
            cooling_one_db=drift_to_loss(r, 1.0, -1),
            reach=(r["pmax"] * r["eta"] - 2 * r["fab"]) / r["kappa"],
        )
    packages = {}
    for name, p in (("liquid", LIQUID), ("air", AIR)):
        packages[name] = dict(band=package_band(p), ramp=package_run(p, 1.0, 1e-4)[1])
    half = packages["air"]["band"] / 2
    light = {}
    for bus in (0.0, 2.0, 5.0, 11.3):
        r = dict(LATERAL, bus=bus)
        cold, hot = lanes_at(r, -half), lanes_at(r, half)
        light[str(bus)] = [max(a, b) for a, b in zip(cold[:3], hot[:3])]
    return dict(
        rings=rings, packages=packages, air_lanes_by_light=light,
        air_hot_worst_db=lanes_at(LATERAL, half)[3],
        # The spec's own heater figure: 40 K at 0.06 nm/K and 4 mW/nm.
        spec_heater_watts=576 * 40 * 0.06 * 4 / 1000,
    )


def main() -> None:
    t = tables()
    if "--text" in sys.argv:
        for group, rows in t.items():
            print(group)
            for k, v in (rows.items() if isinstance(rows, dict) else [("", rows)]):
                print("  ", k, v)
    else:
        print(json.dumps(t, indent=1))


if __name__ == "__main__":
    main()
