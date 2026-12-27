#!/usr/bin/env python3
"""The cold-pack tables of DCI-218, computed a second time (spec_cold.md).

Shares no code with :mod:`twinkit.battery.cold`: its own constants, its own
voltage curve lookup and a fourth-order Runge-Kutta integrator where the model
uses explicit Euler. ``DellProRugged14``'s tests hold the two together.

    python3 tools/rugged_cold_tables.py
"""

from __future__ import annotations

import math

OCV = (3.00, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.99, 4.08, 4.20)
CELLS = 3
AMBIENTS = (25.0, 0.0, -10.0, -20.0, -29.0)
SOAK = ((8.5, 0.0), (8.5, 0.25), (17.0, 0.0), (17.0, 0.25), (26.0, 0.0))
BASE = dict(ea=35_000.0, r25=0.030, r_fix=0.020, mc=270.0, g=0.30, v_cut=9.0)
CAPACITY_AH = 53.5 / (CELLS * (sum(OCV) - (OCV[0] + OCV[-1]) / 2) / 10)


def voc(z: float) -> float:
    z = min(1.0, max(0.0, z))
    i = min(int(z * 10), 9)
    return CELLS * (OCV[i] + (OCV[i + 1] - OCV[i]) * (z * 10 - i))


def ohms(t: float, p: dict) -> float:
    return CELLS * p["r25"] * math.exp(p["ea"] / 8.314462618 * (1 / (t + 273.15) - 1 / 298.15)) + p["r_fix"]


def current(z: float, t: float, watts: float, p: dict) -> float | None:
    """None at the cut-off voltage or past collapse."""
    v, r = voc(z), ohms(t, p)
    under = v * v - 4 * r * watts
    if under < 0:
        return None
    i = (v - math.sqrt(under)) / (2 * r)
    return None if v - i * r < p["v_cut"] else i


def run(watts: float, ambient: float, share: float = 0.0, start: float | None = None,
        dt: float = 1.0, **changes) -> tuple[float, float]:
    """``(hours, watt-hours)`` for one full pack alone under a constant load."""
    p = {**BASE, **changes}
    z, t, seconds = 1.0, ambient if start is None else start, 0.0

    def rates(z: float, t: float) -> tuple[float, float] | None:
        i = current(z, t, watts, p)
        if i is None:
            return None
        heat = i * i * ohms(t, p) + share * watts
        return -i / (CAPACITY_AH * 3600), (heat - p["g"] * (t - ambient)) / p["mc"]

    while True:
        k1 = rates(z, t)
        if k1 is None:
            break
        k2 = rates(z + dt / 2 * k1[0], t + dt / 2 * k1[1])
        k3 = k2 and rates(z + dt / 2 * k2[0], t + dt / 2 * k2[1])
        k4 = k3 and rates(z + dt * k3[0], t + dt * k3[1])
        if k4 is None:
            break
        z += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        t += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        seconds += dt
    return seconds / 3600, watts * seconds / 3600


def avail(z: float, t: float, p: dict = BASE) -> float:
    return p["v_cut"] * (voc(z) - p["v_cut"]) / ohms(t, p)


def threshold(watts: float, **changes) -> float:
    """Solve ``avail(1, T) = watts`` for T in closed form."""
    p = {**BASE, **changes}
    r = p["v_cut"] * (voc(1.0) - p["v_cut"]) / watts
    factor = (r - p["r_fix"]) / (CELLS * p["r25"])
    return 1 / (math.log(factor) * 8.314462618 / p["ea"] + 1 / 298.15) - 273.15


def cooling_minutes(watts: float, start: float = 30.0, ambient: float = -29.0) -> float:
    return BASE["mc"] / BASE["g"] * math.log((start - ambient) / (threshold(watts) - ambient)) / 60


def main() -> None:
    print(f"capacity {CAPACITY_AH:.3f} Ah")
    print("\nPack resistance and most power (full, 50 %, 20 %)")
    for t in AMBIENTS:
        print(f"  {t:6.0f} °C  {ohms(t, BASE):.3f} ohm  "
              + "  ".join(f"{avail(z, t):6.1f} W" for z in (1.0, 0.5, 0.2)))
    print("\nCold-soaked full pack: hours, Wh")
    for t in AMBIENTS:
        cells = [run(w, t, f) for w, f in SOAK]
        print(f"  {t:6.0f} °C  " + " | ".join(f"{h:.2f} h {wh:.1f}" for h, wh in cells))
    print("\nWarm spare (30 °C) into -29 °C")
    for w, f in SOAK[:4]:
        h, wh = run(w, -29.0, f, start=30.0)
        print(f"  {w:4.1f} W f {f:.2f}: {h:.2f} h {wh:.1f} Wh")
    print("\nSpare cooling in the vehicle")
    for w in (26.0, 17.0):
        print(f"  {w:.0f} W needs {threshold(w):.1f} °C: {cooling_minutes(w):.1f} min")
    print("\nSensitivity: 17 W threshold, 26 W threshold, warm spare at 17 W")
    for ea, r25, g, mass in ((35, 30, .30, .27), (30, 30, .30, .27), (40, 30, .30, .27),
                             (35, 25, .30, .27), (35, 40, .30, .27), (35, 30, .15, .27),
                             (35, 30, .60, .27), (35, 30, .30, .265)):
        changes = dict(ea=ea * 1000.0, r25=r25 / 1000.0)
        h, _ = run(17.0, -29.0, start=30.0, g=g, mc=mass * 1000.0, **changes)
        print(f"  Ea {ea} R25 {r25} G {g} m {mass}: {threshold(17.0, **changes):.1f} "
              f"{threshold(26.0, **changes):.1f} {h:.2f} h")


if __name__ == "__main__":
    main()
