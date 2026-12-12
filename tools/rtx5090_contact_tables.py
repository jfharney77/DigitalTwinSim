#!/usr/bin/env python3
"""Recompute every table in NvidiaGeForceRTX5090/spec_contact.md (DCI-168).

    NvidiaGeForceRTX5090/backend/.venv/bin/python tools/rtx5090_contact_tables.py          # print
    ... tools/rtx5090_contact_tables.py --check    # the document agrees
    ... tools/rtx5090_contact_tables.py --write    # rewrite its tables

Independent of ``app/contact.py``: the network, the temperatures, the
Jacobian, the aging integrals and the sweep are written out again here. Only
the constants' values are read from the twin, so the tables follow them.
"""

from __future__ import annotations

import argparse
import itertools
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TWIN = ROOT / "NvidiaGeForceRTX5090"
DOC = TWIN / "spec_contact.md"
sys.path[:0] = [str(TWIN / "backend"), str(ROOT)]

from app.contact import (  # noqa: E402  (constants only)
    AGING_MOHM_PER_YEAR, ALPHA, BOLTZMANN_EV, CEILING_C, NOMINAL, SWEEP,
    T_REF_K, WIRE_MOHM_PER_M_20C,
)

AMPS = 563 / 12
AIR = 35.0
R20 = WIRE_MOHM_PER_M_20C / 1000  # ohm per metre


def c(name):
    return getattr(NOMINAL, name)


def step_map(x, r0, rp0, k, air=AIR):
    """One application of the temperature map to x = [Tc1..Tc6, Tw1..Tw6]."""
    tc, tw = x[:6], x[6:]
    rc = [r0[i] / 1000 * (1 + ALPHA * (tc[i] - 25)) for i in range(6)]
    res = [rc[i] + R20 * k.length_m * (1 + ALPHA * (tw[i] - 20))
           + rp0[i] / 1000 * (1 + ALPHA * (tw[i] - 25)) for i in range(6)]
    total = sum(1 / v for v in res)
    amps = [AMPS / v / total for v in res]
    p = [amps[i] ** 2 * rc[i] for i in range(6)]
    q = [amps[i] ** 2 * R20 * (1 + ALPHA * (tw[i] - 20)) for i in range(6)]
    new_c = [air + k.theta_s * p[i] + k.theta_m * (sum(p) - p[i])
             + k.kappa * k.theta_w * q[i] for i in range(6)]
    new_w = [air + k.theta_w * q[i] for i in range(6)]
    return new_c + new_w, amps, p, q


def fixed_point(r0, k=NOMINAL, air=AIR, tol=1e-10):
    x = [air] * 12
    rp = [k.supply_mohm] * 6
    for n in range(1, 20000):
        new = step_map(x, r0, rp, k, air)[0]
        if max(new) > 2000:
            return None, n
        if max(abs(a - b) for a, b in zip(new, x)) < tol:
            return new, n
        x = [0.5 * a + 0.5 * b for a, b in zip(x, new)]
    return None, 20000


def jacobian(x, r0, k):
    rp = [k.supply_mohm] * 6
    cols = []
    for j in range(12):
        hi, lo = list(x), list(x)
        hi[j] += 1e-4
        lo[j] -= 1e-4
        a = step_map(hi, r0, rp, k)[0]
        b = step_map(lo, r0, rp, k)[0]
        cols.append([(a[i] - b[i]) / 2e-4 for i in range(12)])
    return [[cols[j][i] for j in range(12)] for i in range(12)]


def radius(m):
    """Spectral radius by repeated squaring of the norm."""
    a, log_scale = [row[:] for row in m], 0.0
    power = 1
    for _ in range(12):
        a = [[sum(a[i][k] * a[k][j] for k in range(12)) for j in range(12)]
             for i in range(12)]
        log_scale *= 2
        power *= 2
        norm = max(sum(abs(v) for v in row) for row in a) or 1e-300
        a = [[v / norm for v in row] for row in a]
        log_scale += math.log(norm)
    return math.exp(log_scale / power)


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(v) for v in row) + " |" for row in rows]
    return "\n".join(out)


def t_lemma1():
    wire = R20 * c("length_m") * 1000
    rest = wire + c("supply_mohm")
    good = c("contact_mohm") + rest
    others = 5 / good
    i2 = AMPS ** 2

    def power(r):
        return r / 1000 * i2 / (1 + others * (r + rest)) ** 2

    best = max((n / 1000 for n in range(1000, 60000)), key=power)
    closed = 1 / others + rest
    even = (AMPS / 6) ** 2 * c("contact_mohm") / 1000
    return table(
        ["quantity", "closed form", "grid search"],
        [["r* (mOhm)", f"{closed:.2f}", f"{best:.2f}"],
         ["P_max (mW)", f"{1000 * i2 / (4 * others * 1000 * (1 + others * rest)):.0f}",
          f"{1000 * power(best):.0f}"],
         ["even share (mW)", f"{1000 * even:.0f}", "-"],
         ["ratio", f"{power(best) / even:.2f}", "-"]])


def wire_alone(amps, theta, air):
    t = air
    for _ in range(20000):
        new = air + theta * amps ** 2 * R20 * (1 + ALPHA * (t - 20))
        if new > 5000:
            return None
        if abs(new - t) < 1e-9:
            return new - air
        t = new
    return None


def t_crowding():
    rows = []
    for k_open in range(1, 6):
        amps = AMPS / (6 - k_open)
        cold = wire_alone(amps, c("theta_w"), 20.0)
        warm = wire_alone(amps, c("theta_w"), AIR)
        rows.append([k_open, f"{amps:.1f}",
                     "none" if cold is None else f"{cold:.0f}",
                     "none" if warm is None else f"{warm:.0f}"])
    return table(["paths open", "A per wire", "rise, wire started at 20 C (K)",
                  "rise over 35 C air (K)"], rows)


def t_run():
    rows = []
    for theta in (6.0, 8.0, 12.0, 16.0):
        lo, hi = 1.0, 200.0
        for _ in range(60):
            mid = (lo + hi) / 2
            gain = ALPHA * theta * mid ** 2 * R20
            lo, hi = (mid, hi) if gain < 1 else (lo, mid)
        rows.append([f"{theta:g}", f"{lo:.1f}", "yes" if AMPS > lo else "no"])
    return table(["theta_w (K m/W)", "I_run (A)", "46.9 A runs away"], rows)


def t_contraction():
    rows = []
    for name, r0 in (("six at 6 mOhm", [6.0] * 6),
                     ("one at 16 mOhm", [16.0] + [6.0] * 5),
                     ("two at 1, four at 150 mOhm", [1.0, 1.0] + [150.0] * 4)):
        x, n = fixed_point(r0, tol=1e-6)
        _, amps, p, q = step_map(x, r0, [c("supply_mohm")] * 6, NOMINAL)
        jac = jacobian(x, r0, NOMINAL)
        plain = max(ALPHA * max(c("theta_w") * q[i],
                                c("theta_w") * q[i] + c("theta_s") * p[i]
                                + c("theta_m") * (sum(p) - p[i])) for i in range(6))
        rows.append([name, f"{plain:.3f}",
                     f"{radius(jac):.3f}",
                     f"{max(sum(abs(v) for v in row) for row in jac):.3f}", n])
    return table(["state", "gain without redistribution", "spectral radius of J",
                  "sup norm of J", "damped iterations to 1e-6 K"], rows)


def slopes(k):
    r = k.contact_mohm
    h = 0.01
    hi = fixed_point([r + h] + [r] * 5, k)[0]
    lo = fixed_point([r - h] + [r] * 5, k)[0]
    return (hi[0] - lo[0]) / (2 * h), (hi[1] - lo[1]) / (2 * h)


def t_stability():
    worse, other = slopes(NOMINAL)
    lhs = (c("theta_s") - c("theta_m")) * c("length_m")
    rhs = 2 * c("kappa") * c("theta_w")
    return table(
        ["quantity", "value"],
        [["dT of the worse pin (K per mOhm)", f"{worse:.2f}"],
         ["dT of each other pin (K per mOhm)", f"{other:.2f}"],
         ["spread slope, worse minus other", f"{worse - other:.2f}"],
         ["(theta_s - theta_m) x length (without feedback)", f"{lhs:.1f}"],
         ["2 kappa theta_w (stable when larger)", f"{rhs:.1f}"]])


def even_terminal(r, k=NOMINAL, air=AIR):
    x = fixed_point([r] * 6, k._replace(), air, tol=1e-9)[0] if r < 90 else None
    if x is not None:
        return x[0]
    # Near the critical resistance iteration is slow: solve the equal state.
    i2 = (AMPS / 6) ** 2
    wq = i2 * R20
    tw = (air + k.theta_w * wq * (1 - 20 * ALPHA)) / (1 - k.theta_w * wq * ALPHA)
    big = (k.theta_s + 5 * k.theta_m) * i2 * r / 1000
    return (air + k.kappa * (tw - air) + big * (1 - 25 * ALPHA)) / (1 - big * ALPHA)


def rate(t, ea):
    return AGING_MOHM_PER_YEAR * math.exp(
        -ea / BOLTZMANN_EV * (1 / (t + 273.15) - 1 / T_REF_K))


def years_to(target, ea, n=600):
    """Simpson's rule on dr / rate(T(r))."""
    a = NOMINAL.contact_mohm
    h = (target - a) / n
    f = [1 / rate(even_terminal(a + i * h), ea) for i in range(n + 1)]
    return h / 3 * (f[0] + f[-1] + 4 * sum(f[1:-1:2]) + 2 * sum(f[2:-1:2]))


def t_blowup():
    i2 = (AMPS / 6) ** 2
    crit = 1000 / ((c("theta_s") + 5 * c("theta_m")) * i2 * ALPHA)
    lo, hi = 6.0, crit * 0.999
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if even_terminal(mid) < CEILING_C else (lo, mid)
    beta = (c("theta_s") + 5 * c("theta_m")) * i2 / 1000
    rows = []
    lin = {}
    for ea in (0.5, 0.7, 0.9):
        gamma = ea / (BOLTZMANN_EV * T_REF_K ** 2)
        lin[ea] = 1 / (gamma * beta * AGING_MOHM_PER_YEAR
                       * math.exp(gamma * (even_terminal(6.0) + 273.15 - T_REF_K)))
    for ea in (0.5, 0.7, 0.9):
        rows.append([ea, f"{lin[ea]:.1f}", f"{lin[ea] / lin[0.7]:.2f}",
                     f"{years_to(lo, ea):.1f}"])
    head = table(["E_a (eV)", "linearised t* (model years)", "t*/t*(0.7)",
                  f"exact Arrhenius to {CEILING_C:g} C"], rows)
    return head + (f"\n\nCritical uniform contact resistance {crit:.0f} mOhm; "
                   f"the terminals reach {CEILING_C:g} C at {lo:.0f} mOhm.")


def t_uneven():
    wire = R20 * c("length_m") * 1000
    rows = []
    for name, rest in (("contacts only (the trace's table)", 0.0),
                       ("with wire and supply end", wire + c("supply_mohm"))):
        g = [1 / (r + rest) for r in (1, 1, 11, 11, 11, 11)]
        rows.append([name, f"{AMPS * g[0] / sum(g):.1f}", f"{AMPS * g[2] / sum(g):.1f}"])
    return table(["1 and 11 mOhm contacts", "A on each good pin", "A on each poor pin"], rows)


def t_needs():
    rows = []
    for good in (12.0, 14.9, 19.9, 25.0):
        each = (AMPS - 44) / 4
        ratio = 22 / each
        rows.append([good, f"{each:.2f}", f"{good * ratio:.0f}", f"{good * 11:.0f}"])
    return table(["good path (mOhm)", "A left on each of four",
                  "bad path needed at 46.9 A", "at the ratio 22 A : 2 A (needs 52 A)"], rows)


def holds(k):
    wire = R20 * k.length_m * 1000
    rest = wire + k.supply_mohm
    g = [1 / (r + rest) for r in (1, 1, 11, 11, 11, 11)]
    others = 5 / (k.contact_mohm + rest)
    r_star = 1 / others + rest
    p_max = AMPS ** 2 / (4 * others * 1000 * (1 + others * rest))
    i2 = (AMPS / 6) ** 2
    worse, other = slopes(k)
    return {
        "R1 the wire dilutes the spread": AMPS * g[0] / sum(g) < 22
        and (k.contact_mohm + rest) * 22 / ((AMPS - 44) / 4) - rest > 100,
        "R2 one contact's heat peaks": r_star > 0
        and p_max >= i2 * k.contact_mohm / 1000,
        "R3 even sharing is stable": worse < other,
        "R4 the whole plug can run away": 1000 / (
            (k.theta_s + 5 * k.theta_m) * i2 * ALPHA) > k.contact_mohm,
        "R5 the last wire runs away": ALPHA * k.theta_w * AMPS ** 2 * R20 > 1,
    }


def rise_at_rating(k):
    # The six 12 V contacts at 9.2 A each, 25 C air.
    amps = 9.2
    wq = amps ** 2 * R20
    tw = (25 + k.theta_w * wq * (1 - 20 * ALPHA)) / (1 - k.theta_w * wq * ALPHA)
    big = (k.theta_s + 5 * k.theta_m) * amps ** 2 * k.contact_mohm / 1000
    return (25 + k.kappa * (tw - 25) + big * (1 - 25 * ALPHA)) / (1 - big * ALPHA) - 25


def t_sweep():
    axes = [sorted({lo, getattr(NOMINAL, n), hi}) for n, (lo, hi) in SWEEP.items()]
    counts, total, compliant = {}, 0, 0
    for values in itertools.product(*axes):
        kw = dict(zip(SWEEP, values))
        kw["supply_mohm"] = kw["contact_mohm"]
        k = NOMINAL._replace(**kw)
        ok = rise_at_rating(k) <= 30
        total += 1
        compliant += ok
        for name, held in holds(k).items():
            row = counts.setdefault(name, [0, 0])
            row[0] += held
            row[1] += held and ok
    rows = [[name, f"{a} of {total}", f"{b} of {compliant}",
             "yes" if a == total else "no"] for name, (a, b) in counts.items()]
    return table(["result", "whole box", "points within the 30 K limit", "survives"], rows) + (
        f"\n\nAt the nominal estimates the rise at 9.2 A is {rise_at_rating(NOMINAL):.1f} K.")


def t_cases():
    """Aging by a Heun (second-order) step, not the twin's Euler."""
    rows = []
    for name, r0, air in (("even", [6.0] * 6, 35.0),
                          ("one-worn", [16.0] + [6.0] * 5, 35.0),
                          ("reseated-badly", [1.0, 1.0] + [600.0] * 4, 35.0),
                          ("uniform-hot", [6.0] * 6, 60.0)):
        r, t = list(r0), 0.0
        first = None
        while t < 12:
            x = fixed_point(r, air=air, tol=1e-7)[0]
            if x is None or max(x[:6]) >= CEILING_C:
                break
            amps = step_map(x, r, [c("supply_mohm")] * 6, NOMINAL, air)[1]
            if first is None:
                first = (max(amps), max(x[:6]))
            k1 = [rate(v, c("ea_ev")) for v in x[:6]]
            dt = min(0.1, 0.4 / max(k1), 12 - t)
            y = fixed_point([r[i] + k1[i] * dt for i in range(6)], air=air, tol=1e-7)[0]
            if y is None:
                break
            k2 = [rate(v, c("ea_ev")) for v in y[:6]]
            r = [r[i] + (k1[i] + k2[i]) / 2 * dt for i in range(6)]
            t += dt
        stop = "none within 12" if t >= 12 else (f"{t:.3f}" if t < 0.1 else f"{t:.1f}")
        rows.append([name, f"{first[0]:.1f}", f"{first[1]:.0f}", stop])
    return table(["case", "largest pin at new (A)", "hottest terminal at new (C)",
                  "stops at (model years)"], rows)


TABLES = {
    "lemma1": t_lemma1, "uneven": t_uneven, "needs": t_needs,
    "crowding": t_crowding, "run": t_run, "contraction": t_contraction,
    "stability": t_stability, "blowup": t_blowup, "sweep": t_sweep,
    "cases": t_cases,
}


def render(text: str) -> str:
    for name, build in TABLES.items():
        pattern = re.compile(
            rf"(<!-- table:{name} -->\n).*?(\n<!-- /table -->)", re.S)
        if not pattern.search(text):
            raise SystemExit(f"{DOC.name}: no markers for table {name}")
        body = build()
        text = pattern.sub(lambda m: m.group(1) + body + m.group(2), text)
    return text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    if not (args.check or args.write):
        for name, build in TABLES.items():
            print(f"## {name}\n{build()}\n")
        return 0
    text = DOC.read_text()
    new = render(text)
    if args.write:
        DOC.write_text(new)
        return 0
    if new != text:
        print(f"{DOC} is out of date: run with --write", file=sys.stderr)
        return 1
    print("spec_contact.md agrees with the script")
    return 0


if __name__ == "__main__":
    sys.exit(main())
