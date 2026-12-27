#!/usr/bin/env python3
"""DCI-323, second implementation: fan tones and a hard drive's write rate.

Imports nothing from ``twinkit`` or from any backend. Where
``twinkit/vibration.py`` works with magnitudes, a midpoint rule and bisection,
this file uses complex transfer functions, Simpson's rule, ``math.erf`` and a
scan of every rpm. The seeded wedge-by-wedge simulation of the catalog spec
(seed 321) lives here.

    python3 tools/h710_vibration_tables.py            # every table
    python3 tools/h710_vibration_tables.py --quick    # no simulation

Two drives are tabled. SPEC is the catalog spec's set of estimates. EXOS
takes two figures read from Seagate's Exos X18 SATA product manual on
2026-12-19 (482 ktracks/in; more than 90 % write throughput at 12.5 rad/s^2
of random rotary vibration, 20 to 1,500 Hz) and fits one number to them. The
fan forcing, the carrier's mode and the servo figures are estimates in both.
See ``DellPowerScaleH710/spec_fan_vibration.md``.
"""

from __future__ import annotations

import cmath
import math
import random
import sys

SPEC = dict(B=7, fn=900.0, zm=0.08, k=0.0343, R=0.032, fc=1400.0, zs=0.4,
            pitch=45.0, tw=0.15, tr=0.30, s0=0.033, W=420, spin=7200.0, g=1.0)

#: Read from the Exos X18 SATA product manual (100865854 Rev. A).
EXOS_KTPI = 482.0
EXOS_RV_RAD_S2 = 12.5
EXOS_RV_BAND_HZ = (20.0, 1500.0)
EXOS_RV_THROUGHPUT = 0.90

H710_NODES, H710_DRIVES_PER_NODE, DRIVE_MBPS = 4, 15, 200.0  # the twin's constants

TABLE_RPM = (4000, 5000, 6000, 6500, 7000, 7500, 7700, 8000, 9000, 10000, 12000)


def carrier(f: float, d: dict) -> float:
    """|H| of a base-excited mass on a spring and damper."""
    s = 1j * f / d["fn"]
    return abs((1 + 2 * d["zm"] * s) / (1 + 2 * d["zm"] * s + s * s))


def servo_left(f: float, d: dict) -> float:
    """|S| of a second-order high-pass."""
    s = 1j * f / d["fc"]
    return abs(s * s / (1 + 2 * d["zs"] * s + s * s))


def nm_per_alpha(f: float, d: dict) -> float:
    omega = 2 * math.pi * f
    theta = cmath.polar(1 / (1j * omega) ** 2)[0]  # rad per rad/s^2
    return d["g"] * servo_left(f, d) * d["R"] * theta * 1e9


def alpha(rpm: float, d: dict) -> float:
    return d["k"] * (rpm / 1e3) ** 2 * carrier(d["B"] * rpm / 60, d)


def amplitude(rpm: float, d: dict) -> float:
    return alpha(rpm, d) * nm_per_alpha(d["B"] * rpm / 60, d)


def inside(a: float, b: float, sigma: float) -> float:
    """P(a < n < b) for n ~ N(0, sigma^2)."""
    z = sigma * math.sqrt(2)
    return 0.5 * (math.erf(b / z) - math.erf(a / z))


def p_out(amp: float, limit: float, sigma: float, n: int = 600) -> float:
    """Phase average of the chance of being outside the limit (Simpson)."""
    f = lambda phi: 1 - inside(-limit - amp * math.sin(phi), limit - amp * math.sin(phi), sigma)
    h = 2 * math.pi / n
    total = f(0) + f(2 * math.pi)
    for i in range(1, n):
        total += (4 if i % 2 else 2) * f(i * h)
    return total * h / 3 / (2 * math.pi)


def eta_closed(amp: float, limit: float, d: dict) -> float:
    return 1 / (1 + d["W"] * p_out(amp, limit, d["s0"] * d["pitch"]))


def eta_write(rpm: float, d: dict) -> float:
    return eta_closed(amplitude(rpm, d), d["tw"] * d["pitch"], d)


def eta_read(rpm: float, d: dict) -> float:
    return eta_closed(amplitude(rpm, d), d["tr"] * d["pitch"], d)


def eta_sim(amp: float, f: float, limit: float, d: dict, revs: int, seed: int) -> float:
    rng = random.Random(seed)
    sigma = d["s0"] * d["pitch"]
    dt = 60 / (d["W"] * d["spin"])
    t, done, goal = 0.0, 0, revs * d["W"]
    while done < goal:
        if abs(amp * math.sin(2 * math.pi * f * t) + rng.gauss(0, sigma)) > limit:
            t += d["W"] * dt
        else:
            done += 1
            t += dt
    return goal * dt / t


def band(d: dict, floor: float = 0.9, lo: int = 1000, hi: int = 20000):
    """First and last whole rpm with writes under the floor, by scanning."""
    low = [n for n in range(lo, hi + 1) if eta_write(n, d) < floor]
    return (low[0], low[-1]) if low else None


def worst(d: dict, lo: int = 1000, hi: int = 20000) -> int:
    return max(range(lo, hi + 1), key=lambda n: amplitude(n, d))


def random_nm_per_alpha(d: dict, lo: float, hi: float, n: int = 3000) -> float:
    """RMS residual per rad/s^2 RMS for a flat spectrum (Simpson)."""
    h = (hi - lo) / n
    total = nm_per_alpha(lo, d) ** 2 + nm_per_alpha(hi, d) ** 2
    for i in range(1, n):
        total += (4 if i % 2 else 2) * nm_per_alpha(lo + i * h, d) ** 2
    return math.sqrt(total * h / 3 / (hi - lo))


def eta_random(alpha_rms: float, d: dict, lo: float, hi: float) -> float:
    sigma = math.hypot(d["s0"] * d["pitch"], alpha_rms * random_nm_per_alpha(d, lo, hi))
    return 1 / (1 + d["W"] * (1 - inside(-d["tw"] * d["pitch"], d["tw"] * d["pitch"], sigma)))


def exos() -> dict:
    """The spec's drive with the manual's track pitch, and the feed-forward
    gain at which the manual's rotary vibration leaves exactly 90 %."""
    d = dict(SPEC, pitch=25.4e6 / (EXOS_KTPI * 1e3))
    base = random_nm_per_alpha(d, *EXOS_RV_BAND_HZ)  # g = 1
    limit, sigma0 = d["tw"] * d["pitch"], d["s0"] * d["pitch"]
    # Largest total sigma with 1/(1 + W p) = 0.9, by a secant on sigma.
    want = (1 / EXOS_RV_THROUGHPUT - 1) / d["W"]
    a, b = sigma0, limit
    for _ in range(200):
        m = (a + b) / 2
        if 1 - inside(-limit, limit, m) < want:
            a = m
        else:
            b = m
    d["g"] = math.sqrt(a * a - sigma0 * sigma0) / (EXOS_RV_RAD_S2 * base)
    return d


def forced(d: dict, alpha_at_6000: float) -> dict:
    return dict(d, k=SPEC["k"] * alpha_at_6000 / 3.0)


def pool_write_mbps(e: float) -> float:
    return H710_NODES * H710_DRIVES_PER_NODE * DRIVE_MBPS * e


def main(argv: list[str]) -> int:
    quick = "--quick" in argv
    d = SPEC
    print("Catalog spec's drive (estimates, no feed-forward)")
    print(" rpm    f_bp  alpha   A nm  A/Tw  write   sim    read")
    gap = 0.0
    for n in TABLE_RPM:
        f, a, e = d["B"] * n / 60, amplitude(n, d), eta_write(n, d)
        sim = float("nan") if quick else eta_sim(a, f, d["tw"] * d["pitch"], d, 400, 321)
        if not quick:
            gap = max(gap, abs(sim - e))
        print(f"{n:6d} {f:6.0f} {alpha(n, d):6.2f} {a:6.2f} {a / (d['tw'] * d['pitch']):5.2f} "
              f"{e:6.3f} {sim:6.3f} {eta_read(n, d):8.5f}")
    if not quick:
        print(f"largest closed-form to simulation gap: {gap:.3f}")
    w, b = worst(d), band(d)
    print(f"quiet write {eta_closed(0, d['tw'] * d['pitch'], d):.4f}")
    print(f"worst {w} rpm, write {eta_write(w, d):.4f}, read {eta_read(w, d):.5f}, "
          f"pool write {pool_write_mbps(eta_write(w, d)):.0f} MB/s")
    print(f"band {b}, fan power ratio {(b[1] / b[0]) ** 3:.3f}")

    e = exos()
    print(f"\nDrive fitted to the Exos X18 manual: pitch {e['pitch']:.2f} nm, "
          f"feed-forward gain {e['g']:.4f} ({20 * math.log10(e['g']):.1f} dB)")
    print(f"check: write at 12.5 rad/s^2 random = {eta_random(12.5, e, *EXOS_RV_BAND_HZ):.4f}")
    for a6 in (3.0, 6.0, 12.0):
        x = forced(e, a6)
        w = worst(x)
        print(f"forcing {a6:4.1f} rad/s^2 at 6,000 rpm: worst {w} rpm, write {eta_write(w, x):.4f}, "
              f"read {eta_read(w, x):.6f}, band {band(x)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
