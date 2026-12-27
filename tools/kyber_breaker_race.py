#!/usr/bin/env python3
"""Recompute every table in NvidiaKyber800VDC/spec_fault_race.md (DCI-258).

    NvidiaKyber800VDC/backend/.venv/bin/python tools/kyber_breaker_race.py          # print
    ... tools/kyber_breaker_race.py --check    # the document agrees
    ... tools/kyber_breaker_race.py --write    # rewrite its tables

Independent of ``app/breaker_race.py``. That module evaluates closed forms;
this file integrates the circuit's two first-order equations step by step
with fourth-order Runge-Kutta and reads everything off the trajectory:

    L di/dt = v - R i        (v: capacitor voltage, i: loop current)
    C dv/dt = -i             (and v stays at zero once it gets there)

The trip instant is where the stepped current crosses the threshold; the
opening is ``delay`` later on the same trajectory; I squared t is summed by
Simpson's rule over the steps; the peak is the largest current seen. Only the
constants' values are read from the twin, so the tables follow them.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TWIN = ROOT / "NvidiaKyber800VDC"
DOC = TWIN / "spec_fault_race.md"
sys.path[:0] = [str(TWIN / "backend"), str(ROOT)]

from app.breaker_race import (  # noqa: E402  (constants only)
    BUS_VOLTS, CAP_CHOICES_MF, CF_BUS_VOLTS, CF_RATED_AMPS, DEFAULT_CAP_MF,
    DEFAULT_DELAY_US, DEFAULT_LOOP_UH, DELAY_CHOICES_US, LOOP_CHOICES_UH,
    LOOP_OHMS, MCCB_OPEN_S, PAGE_CIRCUIT_MF, PAGE_CIRCUIT_OHMS,
    PAGE_CIRCUIT_UH, RATED_AMPS, RECTIFIER_LIMIT_MULTIPLE, SPEC_MCCB_OPEN_S,
    TRIP_MULTIPLE,
)

STEP_S = 10e-9
BEGIN, END = "<!-- tables:begin -->", "<!-- tables:end -->"


def _derivative(i: float, v: float, volts_clamped: bool, big_l: float, r: float, c: float):
    return (v - r * i) / big_l, (0.0 if volts_clamped else -i / c)


def _rk4(i: float, v: float, h: float, big_l: float, r: float, c: float) -> tuple[float, float]:
    clamped = v <= 0.0
    k1 = _derivative(i, v, clamped, big_l, r, c)
    k2 = _derivative(i + 0.5 * h * k1[0], v + 0.5 * h * k1[1], clamped, big_l, r, c)
    k3 = _derivative(i + 0.5 * h * k2[0], v + 0.5 * h * k2[1], clamped, big_l, r, c)
    k4 = _derivative(i + h * k3[0], v + h * k3[1], clamped, big_l, r, c)
    i2 = i + h / 6.0 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
    v2 = v + h / 6.0 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
    return i2, max(0.0, v2)


def integrate(volts: float, cap_f: float, loop_h: float, ohms: float, end_s: float,
              trip_amps: float | None = None, delay_s: float = 0.0) -> dict:
    """March from the instant of the short to ``end_s``, or to the opening of
    a trip-and-delay breaker if ``trip_amps`` is given and reached.

    The step is 10 ns for the first 50 us, where the breaker acts, then 100 ns
    to 5 ms and 1 us after that; the circuit's own time constants are tens to
    hundreds of microseconds."""
    t, i, v = 0.0, 0.0, volts
    i2t = 0.0
    peak, peak_t = 0.0, 0.0
    trip_t = None
    stop = end_s
    while t < stop - 1e-18:
        h = STEP_S if t < 50e-6 else (100e-9 if t < 5e-3 else 1e-6)
        h = min(h, stop - t)
        i_mid, _ = _rk4(i, v, 0.5 * h, loop_h, ohms, cap_f)
        i_new, v_new = _rk4(i, v, h, loop_h, ohms, cap_f)
        if trip_amps is not None and trip_t is None and i_new >= trip_amps:
            # Refine the crossing inside this step by bisection on the step size.
            lo, hi = 0.0, h
            for _ in range(50):
                mid = 0.5 * (lo + hi)
                if _rk4(i, v, mid, loop_h, ohms, cap_f)[0] < trip_amps:
                    lo = mid
                else:
                    hi = mid
            trip_t = t + hi
            stop = trip_t + delay_s
            if stop < t + h:  # opens inside this very step
                h = stop - t
                i_mid, _ = _rk4(i, v, 0.5 * h, loop_h, ohms, cap_f)
                i_new, v_new = _rk4(i, v, h, loop_h, ohms, cap_f)
        i2t += h / 6.0 * (i * i + 4.0 * i_mid * i_mid + i_new * i_new)
        t += h
        i, v = i_new, v_new
        if i > peak:
            peak, peak_t = i, t
    return {
        "t": t, "amps": i, "volts": v, "i2t": i2t, "peak": peak, "peak_t": peak_t,
        "trip_t": trip_t, "inductor_j": 0.5 * loop_h * i * i,
        "cap_released_j": 0.5 * cap_f * (volts * volts - v * v),
        "resistor_j": ohms * i2t,
    }


def unprotected(volts: float, cap_mf: float, loop_uh: float, ohms: float = LOOP_OHMS,
                end_s: float = 2e-3) -> dict:
    return integrate(volts, cap_mf * 1e-3, loop_uh * 1e-6, ohms, end_s)


def sscb(volts: float, cap_mf: float, loop_uh: float, trip_amps: float, delay_us: float,
         ohms: float = LOOP_OHMS) -> dict:
    return integrate(volts, cap_mf * 1e-3, loop_uh * 1e-6, ohms, 2e-3, trip_amps, delay_us * 1e-6)


def first_ring_i2t(volts: float, cap_mf: float, loop_uh: float, ohms: float = LOOP_OHMS) -> float:
    """I squared t of the first half-cycle with no diode clamp: march the bare
    ring until the current comes back to zero."""
    big_l, c = loop_uh * 1e-6, cap_mf * 1e-3
    i, v, t, total = 0.0, volts, 0.0, 0.0
    h = 20e-9
    while True:
        def f(ii, vv):
            return (vv - ohms * ii) / big_l, -ii / c
        k1 = f(i, v)
        k2 = f(i + 0.5 * h * k1[0], v + 0.5 * h * k1[1])
        k3 = f(i + 0.5 * h * k2[0], v + 0.5 * h * k2[1])
        k4 = f(i + h * k3[0], v + h * k3[1])
        i2 = i + h / 6.0 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        v2 = v + h / 6.0 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        if i2 <= 0.0 and t > 0.0:
            frac = i / (i - i2)
            return total + 0.5 * frac * h * i * i
        total += 0.5 * h * (i * i + i2 * i2)
        i, v, t = i2, v2, t + h


TRIP = TRIP_MULTIPLE * RATED_AMPS


def tables() -> str:
    out = []
    base = unprotected(BUS_VOLTS, DEFAULT_CAP_MF, DEFAULT_LOOP_UH, end_s=MCCB_OPEN_S)
    o = sscb(BUS_VOLTS, DEFAULT_CAP_MF, DEFAULT_LOOP_UH, TRIP, DEFAULT_DELAY_US)
    limit = RECTIFIER_LIMIT_MULTIPLE * RATED_AMPS
    out += [
        f"Base case ({DEFAULT_CAP_MF:g} mF, {DEFAULT_LOOP_UH:g} µH, {LOOP_OHMS * 1e3:g} mΩ, "
        f"trip {TRIP:,.0f} A, delay {DEFAULT_DELAY_US:g} µs), by step-by-step integration:", "",
        f"- Rise rate {BUS_VOLTS / DEFAULT_LOOP_UH:,.0f} A/µs.",
        f"- Unprotected peak {base['peak'] / 1e3:.2f} kA at {base['peak_t'] * 1e6:.1f} µs; "
        f"{0.5 * DEFAULT_CAP_MF * 1e-3 * BUS_VOLTS**2:,.0f} J stored.",
        f"- Solid-state breaker: trips at {o['trip_t'] * 1e6:.2f} µs, opens at "
        f"{o['t'] * 1e6:.2f} µs carrying {o['amps']:,.0f} A; ½LI² = {o['inductor_j']:.2f} J; "
        f"I²t = {o['i2t']:.1f} A²s; capacitors still at {o['volts']:.1f} V.",
        f"- Energy at that instant: capacitors gave up {o['cap_released_j']:.3f} J = "
        f"{o['inductor_j']:.3f} J in the inductance + {o['resistor_j']:.3f} J in the resistance.",
        f"- Moulded-case breaker at {MCCB_OPEN_S * 1e3:g} ms: peak {base['peak'] / 1e3:.2f} kA, "
        f"I²t from the capacitors {base['i2t']:,.0f} A²s ({base['resistor_j']:,.0f} J), plus up to "
        f"{limit * limit * MCCB_OPEN_S:,.0f} A²s from the rectifier at {limit:,.0f} A "
        f"({limit * limit * SPEC_MCCB_OPEN_S:,.0f} A²s at the catalog item's {SPEC_MCCB_OPEN_S * 1e3:g} ms).",
        f"- First half-cycle of the bare ring, no diodes: I²t = "
        f"{first_ring_i2t(BUS_VOLTS, DEFAULT_CAP_MF, DEFAULT_LOOP_UH):,.0f} A²s.",
        "",
        f"Capacitance and inductance (delay {DEFAULT_DELAY_US:g} µs):", "",
        "| C | L | Unprotected peak | at | Opens at | I_open | ½LI² |",
        "|---|---|---|---|---|---|---|",
    ]
    for cap in CAP_CHOICES_MF:
        for loop in LOOP_CHOICES_UH:
            u = unprotected(BUS_VOLTS, cap, loop)
            s = sscb(BUS_VOLTS, cap, loop, TRIP, DEFAULT_DELAY_US)
            out.append(
                f"| {cap:g} mF | {loop:g} µH | {u['peak'] / 1e3:.1f} kA | {u['peak_t'] * 1e6:.0f} µs | "
                f"{s['t'] * 1e6:.2f} µs | {s['amps'] / 1e3:.3f} kA | {s['inductor_j']:.2f} J |"
            )
    out += ["", f"Delay ({DEFAULT_CAP_MF:g} mF, {DEFAULT_LOOP_UH:g} µH):", "",
            "| Delay | Opens at | I_open | I_trip + (V/L)τ | ½LI² |", "|---|---|---|---|---|"]
    for d in DELAY_CHOICES_US:
        s = sscb(BUS_VOLTS, DEFAULT_CAP_MF, DEFAULT_LOOP_UH, TRIP, d)
        out.append(
            f"| {d:g} µs | {s['t'] * 1e6:.2f} µs | {s['amps'] / 1e3:.3f} kA | "
            f"{(TRIP + BUS_VOLTS / DEFAULT_LOOP_UH * d) / 1e3:.3f} kA | {s['inductor_j']:.2f} J |"
        )
    out += ["", "Opening current across the three capacitances, percent spread:", "",
            "| L | " + " | ".join(f"τ = {d:g} µs" for d in DELAY_CHOICES_US) + " |",
            "|---|" + "---|" * len(DELAY_CHOICES_US)]
    for loop in LOOP_CHOICES_UH:
        cells = []
        for d in DELAY_CHOICES_US:
            amps = [sscb(BUS_VOLTS, cap, loop, TRIP, d)["amps"] for cap in CAP_CHOICES_MF]
            cells.append(f"{100 * (max(amps) / min(amps) - 1):.2f}%")
        out.append(f"| {loop:g} µH | " + " | ".join(cells) + " |")
    low = unprotected(CF_BUS_VOLTS, DEFAULT_CAP_MF, DEFAULT_LOOP_UH)
    page = sscb(BUS_VOLTS, PAGE_CIRCUIT_MF, PAGE_CIRCUIT_UH, TRIP, DEFAULT_DELAY_US, PAGE_CIRCUIT_OHMS)
    page_u = unprotected(BUS_VOLTS, PAGE_CIRCUIT_MF, PAGE_CIRCUIT_UH, PAGE_CIRCUIT_OHMS)
    out += [
        "",
        f"The same capacitors and loop at {CF_BUS_VOLTS} V: peak {low['peak']:,.0f} A at "
        f"{low['peak_t'] * 1e6:.1f} µs, {100 * low['peak'] / CF_RATED_AMPS:.1f}% of the rated "
        f"{CF_RATED_AMPS:,.0f} A; a trip at {TRIP_MULTIPLE * CF_RATED_AMPS:,.0f} A is never reached; "
        f"{0.5 * DEFAULT_CAP_MF * 1e-3 * CF_BUS_VOLTS**2:.2f} J stored.",
        "",
        f"The DC fault page's circuit ({PAGE_CIRCUIT_MF:g} mF, {PAGE_CIRCUIT_UH:g} µH, "
        f"{PAGE_CIRCUIT_OHMS * 1e3:g} mΩ): unprotected peak {page_u['peak'] / 1e3:.1f} kA; the same "
        f"breaker opens at {page['t'] * 1e6:.2f} µs carrying {page['amps'] / 1e3:.3f} kA, "
        f"½LI² = {page['inductor_j']:.2f} J.",
    ]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    block = tables()
    if args.check or args.write:
        text = DOC.read_text()
        head, rest = text.split(BEGIN, 1)
        old, tail = rest.split(END, 1)
        if args.write:
            DOC.write_text(f"{head}{BEGIN}\n{block}\n{END}{tail}")
            print(f"wrote {DOC.relative_to(ROOT)}")
            return 0
        if old.strip() != block.strip():
            print(f"{DOC.relative_to(ROOT)}: tables are stale; run with --write")
            return 1
        print(f"{DOC.relative_to(ROOT)}: tables agree")
        return 0
    print(block)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
