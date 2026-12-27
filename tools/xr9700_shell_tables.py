#!/usr/bin/env python3
"""Reproduce DCI-188's XR9700 shell-balance tables, independently of the twin.

Stdlib only, and nothing is imported from ``DellPowerEdgeXR9700/backend``:
the equations are typed again here so that the twin's ``weather.py`` and this
file have to agree from two directions.

    python3 tools/xr9700_shell_tables.py            # print the tables
    python3 tools/xr9700_shell_tables.py --json     # the same, for the tests

``--json`` carries three sets. ``cosine`` and ``ashrae`` are the corrected
model on the two design-day shapes. ``asSpecified`` reproduces the numbers
printed in DCI-188, which its scratch script got by leaving out the
ground-reflected light on the bottom face (cosine day): 133 W on the dark
box at 15:00 where the model the spec states gives 140 W.

Every constant is a textbook approximation or an illustration. None is Dell's
thermal data. See DellPowerEdgeXR9700/spec_shell_balance.md.
"""

from __future__ import annotations

import json
import math
import sys

SIGMA = 5.670374e-8
EPS = 0.9
R_IN, R_PLATE = 0.01, 0.08
Q_SEALED, Q_SOC, LIMIT = 390.0, 240.0, 95.0
T_REF, V_REF, R_REF = 46.0, 1.0, 0.05
LAT, DEC = math.radians(33.4), math.radians(23.45)
DIFFUSE, ALBEDO, RANGE_K = 100.0, 0.2, 14.0
C_SHELL = 8000.0

#: Hourly fraction of the daily range below the maximum, hours 1..24, as
#: EnergyPlus hard-codes it (ASHRAE 2009 Handbook of Fundamentals).
ASHRAE = [0.88, 0.92, 0.95, 0.98, 1.0, 0.98, 0.91, 0.74, 0.55, 0.38, 0.23, 0.13,
          0.05, 0.00, 0.00, 0.06, 0.14, 0.24, 0.39, 0.50, 0.59, 0.68, 0.75, 0.82]

# (area m2, azimuth deg from north through east, tilt from horizontal deg)
FACES = {
    "ew": [(0.12, 90, 90), (0.12, 270, 90), (0.0375, 0, 90), (0.0375, 180, 90),
           (0.05, 0, 0), (0.05, 0, 180)],
    "ns": [(0.12, 0, 90), (0.12, 180, 90), (0.0375, 90, 90), (0.0375, 270, 90),
           (0.05, 0, 0), (0.05, 0, 180)],
}
A_RAD = sum(a for a, _, _ in FACES["ew"])


def air_c(hour: float, t_max: float, profile: str) -> float:
    if profile == "cosine":
        return t_max - RANGE_K / 2 * (1 - math.cos(2 * math.pi * (hour - 15) / 24))
    h = hour % 24
    lo = int(math.floor(h))
    frac = h - lo
    a, b = ASHRAE[(lo - 1) % 24], ASHRAE[lo % 24]
    return t_max - RANGE_K * (a + (b - a) * frac)


def sun_vector(hour: float):
    """Unit vector to the sun as (east, north, up)."""
    w = math.radians(15 * (hour - 12))
    east = -math.cos(DEC) * math.sin(w)
    north = math.cos(LAT) * math.sin(DEC) - math.sin(LAT) * math.cos(DEC) * math.cos(w)
    up = math.sin(LAT) * math.sin(DEC) + math.cos(LAT) * math.cos(DEC) * math.cos(w)
    return east, north, up


def face_wm2(hour: float, azimuth: float, tilt: float) -> float:
    e, n, u = sun_vector(hour)
    if u <= 0:
        return 0.0
    beam = 1353 * 0.7 ** ((1 / u) ** 0.678)
    az, beta = math.radians(azimuth), math.radians(tilt)
    normal = (math.sin(beta) * math.sin(az), math.sin(beta) * math.cos(az), math.cos(beta))
    cos_i = e * normal[0] + n * normal[1] + u * normal[2]
    ghi = beam * u + DIFFUSE
    return (beam * max(0.0, cos_i) + DIFFUSE * (1 + math.cos(beta)) / 2
            + ALBEDO * ghi * (1 - math.cos(beta)) / 2)


def sun_w(hour: float, alpha: float, orientation: str, bottom: bool = True) -> float:
    return alpha * sum(a * face_wm2(hour, az, tilt) for a, az, tilt in FACES[orientation]
                       if bottom or tilt != 180)


def sky_k(t_a_c: float) -> float:
    return 0.0552 * (t_a_c + 273.15) ** 1.5


def out_w(t_s_c: float, t_a_c: float, wind: float, a_conv: float) -> float:
    return ((5.7 + 3.8 * wind) * a_conv * (t_s_c - t_a_c)
            + EPS * SIGMA * A_RAD * ((t_s_c + 273.15) ** 4 - sky_k(t_a_c) ** 4))


def bisect(f, lo: float, hi: float) -> float:
    """Root of an increasing function."""
    for _ in range(70):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def a_conv_calibrated() -> float:
    t_s = T_REF + Q_SEALED * R_REF - Q_SEALED * R_IN
    return bisect(lambda a: out_w(t_s, T_REF, V_REF, a) - Q_SEALED, 0.1, 20.0)


A_CONV = a_conv_calibrated()


def shell_c(q: float, t_a: float, wind: float) -> float:
    return bisect(lambda t: out_w(t, t_a, wind, A_CONV) - q, -80.0, 250.0)


def silicon(t_s: float) -> float:
    return t_s + Q_SEALED * R_IN + Q_SOC * R_PLATE


def peak(alpha: float, orientation: str, wind: float, t_max: float = 46.0,
         profile: str = "ashrae", sun: bool = True, bottom: bool = True):
    """(silicon C, solar hour, sun W) at the worst quarter-hour."""
    worst = None
    for i in range(96):
        hour = i * 0.25
        q_sun = sun_w(hour, alpha, orientation, bottom) if sun else 0.0
        t = silicon(shell_c(Q_SEALED + q_sun, air_c(hour, t_max, profile), wind))
        if worst is None or t > worst[0]:
            worst = (t, hour, q_sun)
    return worst


def hottest_day(alpha: float, orientation: str, wind: float, profile: str,
                bottom: bool = True) -> float:
    return bisect(lambda t: peak(alpha, orientation, wind, t, profile, bottom=bottom)[0]
                  - LIMIT, 20.0, 90.0)


def transient_peak(alpha: float, orientation: str, wind: float, profile: str):
    """Explicit Euler over two design days, dt = 30 s, pump at full flow.
    Returns (peak silicon C on day two, its solar hour, time constant s)."""
    dt = 30.0
    t_s = shell_c(Q_SEALED, air_c(0, 46.0, profile), wind)
    best = None
    for i in range(int(2 * 86400 / dt)):
        hour = (i * dt / 3600.0) % 24
        t_a = air_c(hour, 46.0, profile)
        q = Q_SEALED + sun_w(hour, alpha, orientation)
        t_s += dt * (q - out_w(t_s, t_a, wind, A_CONV)) / C_SHELL
        if i * dt >= 86400 and (best is None or silicon(t_s) > best[0]):
            best = (silicon(t_s), hour)
    t_ref = 334.75
    g_out = (5.7 + 3.8 * wind) * A_CONV + 4 * EPS * SIGMA * A_RAD * t_ref ** 3
    return best[0], best[1], C_SHELL * (1 / g_out + R_IN)


PAINTS = [("white", 0.25), ("gray", 0.5), ("dark", 0.9)]
PEAK_ROWS = [(1.0, "white"), (1.0, "gray"), (1.0, "dark"), (0.0, "white"),
             (0.0, "dark"), (3.0, "dark")]


def tables(profile: str, bottom: bool = True) -> dict:
    alpha = dict(PAINTS)

    def at(a, o, v, **kw):
        return peak(a, o, v, profile=profile, bottom=bottom, **kw)[0]

    return {
        "peak": [
            {"wind": v, "paint": p,
             "ns": round(at(alpha[p], "ns", v), 1),
             "ew": round(at(alpha[p], "ew", v), 1),
             "sunK": round(at(alpha[p], "ew", v) - at(alpha[p], "ew", v, sun=False), 1)}
            for v, p in PEAK_ROWS
        ],
        "noSun": {f"{v:g}": round(silicon(shell_c(Q_SEALED, 46.0, v)), 2)
                  for v in (0.0, 1.0, 3.0)},
        "hottestDay": {f"{v:g}": {p: round(hottest_day(a, "ew", v, profile, bottom), 1)
                                  for p, a in PAINTS}
                       for v in (0.0, 1.0, 3.0)},
    }


def main() -> None:
    result = {"aConvM2": round(A_CONV, 3), "cosine": tables("cosine"),
              "ashrae": tables("ashrae"),
              "asSpecified": tables("cosine", bottom=False),
              "darkSunWattsAt15": {"asSpecified": round(sun_w(15, 0.9, "ew", False)),
                                   "corrected": round(sun_w(15, 0.9, "ew"))}}
    if "--json" in sys.argv:
        print(json.dumps(result))
        return
    print(f"calibrated finned area A_c = {A_CONV:.3f} m2; sky at 46 C = "
          f"{sky_k(46) - 273.15:.1f} C")
    for profile in ("asSpecified", "cosine", "ashrae"):
        t = result[profile]
        print(f"\n== {profile} ==\nPeak silicon C on a 46 C day (limit 95)")
        print("wind  paint   NS     EW     sun K (EW)")
        for r in t["peak"]:
            print(f"{r['wind']:<5g} {r['paint']:<7} {r['ns']:<6} {r['ew']:<6} +{r['sunK']}")
        print(f"no sun at 46 C: {t['noSun']}")
        print("Hottest design-day maximum under 95 C (EW)")
        for v, row in t["hottestDay"].items():
            print(f"wind {v}: {row}")
        if profile == "asSpecified":
            continue
        tr = transient_peak(0.5, "ew", 1.0, profile)
        qs = peak(0.5, "ew", 1.0, profile=profile)
        print(f"transient (gray, EW, 1 m/s): {tr[0]:.2f} C at {tr[1]:.2f} h, tau {tr[2]:.0f} s; "
              f"quasi-steady {qs[0]:.2f} C at {qs[1]:.2f} h, sun {qs[2]:.0f} W")
        d = peak(0.9, "ew", 1.0, profile=profile)
        print(f"dark EW 1 m/s peak sun {d[2]:.0f} W at {d[1]:.2f} h")


if __name__ == "__main__":
    main()
