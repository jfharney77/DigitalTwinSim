#!/usr/bin/env python3
"""Recompute every table in DellPowerEdgeXE8812/spec_room.md (DCI-403).

This is the second implementation of the rack-boundary room ledger. It
imports nothing from the repo: it has its own copy of the air rows, its own
interpolation, its own correlations and its own root finder (regula falsi
with the Illinois rule, where ``backend/app/room.py`` bisects). The twin's
``tests/test_room.py`` runs it with ``--json`` and compares the two.

    python3 tools/xe8812_room_tables.py           # the tables, as text
    python3 tools/xe8812_room_tables.py --json    # the pinned numbers

Standard library only.
"""

from __future__ import annotations

import json
import math
import sys

# --- inputs -------------------------------------------------------------------

SIGMA = 5.670374419e-8      # W/(m^2 K^4), CODATA 2018 (exact)
G0 = 9.80665                # m/s^2, standard gravity (exact)
KELVIN = 273.15

# Dry air at 1 atm. Engineering ToolBox, "Dry Air - Thermodynamic and Physical
# Properties", rows 250 to 400 K as printed: T (K), kinematic viscosity
# (1e-5 m^2/s), thermal conductivity (1e-5 kW/(m K)), Prandtl number.
AIR = (
    (250.0, 1.132, 2.227, 0.720),
    (275.0, 1.343, 2.428, 0.713),
    (300.0, 1.568, 2.624, 0.707),
    (325.0, 1.807, 2.816, 0.701),
    (350.0, 2.056, 3.003, 0.697),
    (375.0, 2.317, 3.186, 0.692),
    (400.0, 2.591, 3.365, 0.688),
)

# Engine figures (DellPowerEdgeXE8812/backend/app/engine.py).
BOARD_FULL_W = 80 + 1100 + 6800 + 350
BOARDS = 36
IT_FULL_W = BOARD_FULL_W * BOARDS
FLOW_LPM = 450
RHO_KG_L = 1.01956          # Dow, 30 % PG by volume, 40 C row
CP_J_KG_K = 3903.0          # the same row

# Estimates (spec_room.md says where each comes from).
ROOM_C = 25.0
EMISSIVITY = 0.9
LOOSE_G = 5.0               # W/(m^2 K), coolant to skin
RACK_W, RACK_D, RACK_H = 0.6, 1.2, 2.2    # m
BUS_R_OHM = 20e-6
BUS_TAPS = 36
SHELF_RATED_W = 300_000.0
SHELF_POINTS = ((0.10, 0.94), (0.50, 0.975), (1.00, 0.975))   # (load fraction, efficiency)

# The trace's steps: phase, watts a board, L/min (engine.py).
STEPS = (
    ("off", 0, 0), ("fill", 0, 120), ("verify", 0, 450), ("power", 80, 450),
    ("boot", 980, 450), ("gpuinit", 3980, 450), ("fuse", 4180, 450),
    ("fabric", 4480, 450), ("load", 8330, 450), ("steady", 8330, 450),
)


# --- air ----------------------------------------------------------------------

def air(t_k: float) -> tuple[float, float, float]:
    """(nu m^2/s, k W/(m K), Pr) by straight lines between printed rows."""
    if not AIR[0][0] <= t_k <= AIR[-1][0]:
        raise ValueError(f"{t_k} K is outside the table")
    for lo, hi in zip(AIR, AIR[1:]):
        if t_k <= hi[0]:
            w = (t_k - lo[0]) / (hi[0] - lo[0])
            nu = lo[1] + w * (hi[1] - lo[1])
            k = lo[2] + w * (hi[2] - lo[2])
            pr = lo[3] + w * (hi[3] - lo[3])
            return nu * 1e-5, k * 1e-2, pr
    raise AssertionError


def sutherland_nu(t_k: float) -> float:
    """A check on the transcription: Sutherland viscosity over ideal-gas
    density at 101,325 Pa. Not used in any table."""
    mu = 1.716e-5 * (t_k / 273.15) ** 1.5 * (273.15 + 110.4) / (t_k + 110.4)
    rho = 101325.0 / (287.05 * t_k)
    return mu / rho


# --- correlations -------------------------------------------------------------

def rayleigh(ts_c: float, ta_c: float, length_m: float) -> float:
    tf = (ts_c + ta_c) / 2 + KELVIN
    nu, _, pr = air(tf)
    return G0 * (1.0 / tf) * (ts_c - ta_c) * length_m ** 3 * pr / nu ** 2


def h_vertical(ts_c: float, ta_c: float, height_m: float) -> float:
    """Churchill and Chu (1975), all Ra, isothermal vertical plate."""
    if ts_c <= ta_c:
        return 0.0
    tf = (ts_c + ta_c) / 2 + KELVIN
    _, k, pr = air(tf)
    ra = rayleigh(ts_c, ta_c, height_m)
    nu_l = (0.825 + 0.387 * ra ** (1 / 6)
            / (1 + (0.492 / pr) ** (9 / 16)) ** (8 / 27)) ** 2
    return nu_l * k / height_m


def h_up(ts_c: float, ta_c: float, length_m: float) -> float:
    """Hot plate facing up: the larger of 0.54 Ra^(1/4) and 0.15 Ra^(1/3)."""
    if ts_c <= ta_c:
        return 0.0
    tf = (ts_c + ta_c) / 2 + KELVIN
    _, k, _ = air(tf)
    ra = rayleigh(ts_c, ta_c, length_m)
    return max(0.54 * ra ** 0.25, 0.15 * ra ** (1 / 3)) * k / length_m


def h_rad(ts_c: float, ta_c: float, eps: float) -> float:
    a, b = ts_c + KELVIN, ta_c + KELVIN
    return eps * SIGMA * (a * a + b * b) * (a + b)


def loss_flux(ts_c, ta_c, orientation, length_m, eps):
    """W/m^2 leaving a skin at ts_c."""
    hc = (h_vertical if orientation == "vertical" else h_up)(ts_c, ta_c, length_m)
    return (hc + h_rad(ts_c, ta_c, eps)) * (ts_c - ta_c)


def skin(tc_c, ta_c, g, orientation, length_m, eps):
    """(skin C, W/m^2). g None is the bound: the skin at coolant temperature.
    Regula falsi, Illinois rule, on f = g (tc - ts) - loss(ts)."""
    if tc_c <= ta_c:
        return ta_c, 0.0
    if g is None:
        return tc_c, loss_flux(tc_c, ta_c, orientation, length_m, eps)

    def f(ts):
        return g * (tc_c - ts) - loss_flux(ts, ta_c, orientation, length_m, eps)

    a, b = ta_c, tc_c
    fa, fb = f(a), f(b)
    for _ in range(200):
        c = b - fb * (b - a) / (fb - fa)
        fc = f(c)
        if abs(fc) < 1e-10 or abs(b - a) < 1e-10:
            break
        if fc * fb < 0:
            a, fa = b, fb
        else:
            fa *= 0.5
        b, fb = c, fc
    return c, g * (tc_c - c)


# --- the rack -----------------------------------------------------------------

def surfaces(position: str):
    """(id, area m^2, orientation, characteristic length m)."""
    top_l = (RACK_W * RACK_D) / (2 * (RACK_W + RACK_D))     # area / perimeter
    out = [
        ("front", RACK_W * RACK_H, "vertical", RACK_H),
        ("rear", RACK_W * RACK_H, "vertical", RACK_H),
        ("top", RACK_W * RACK_D, "up", top_l),
    ]
    if position == "end-of-row":
        out.append(("side", RACK_D * RACK_H, "vertical", RACK_H))
    return out


def surface_watts(mean_c, position, g, eps=EMISSIVITY, room_c=ROOM_C):
    return sum(area * skin(mean_c, room_c, g, o, length, eps)[1]
               for _, area, o, length in surfaces(position))


def rise_c(it_w: float, flow_lpm: float = FLOW_LPM) -> float:
    return it_w / (flow_lpm / 60.0 * RHO_KG_L * CP_J_KG_K)


def busbar_w(it_w, volts, feed="end", r=BUS_R_OHM, n=BUS_TAPS):
    i = it_w / volts
    if feed == "end":
        return i * i * r * (n + 1) * (2 * n + 1) / (6 * n * n)
    h = n // 2
    return 2 * (i / 2) ** 2 * (r / 2) * (h + 1) * (2 * h + 1) / (6 * h * h)


def busbar_by_segments(it_w, volts, r=BUS_R_OHM, n=BUS_TAPS):
    """The end-fed sum done segment by segment, to check the closed form."""
    i = it_w / volts
    return sum((i * (n - j + 1) / n) ** 2 * (r / n) for j in range(1, n + 1))


def curve_loss(output_w: float) -> float:
    """Shelf loss on the three-point curve: the parabola through the three
    loss points x (1/eta - 1), in Lagrange form."""
    if output_w <= 0:
        return 0.0
    x = output_w / SHELF_RATED_W
    pts = [(xi, xi * (1 / eta - 1)) for xi, eta in SHELF_POINTS]
    total = 0.0
    for i, (xi, yi) in enumerate(pts):
        term = yi
        for j, (xj, _) in enumerate(pts):
            if j != i:
                term *= (x - xj) / (xi - xj)
        total += term
    return total * SHELF_RATED_W


def step_range(board_w: float, flow_lpm: float, boards: int = BOARDS):
    """(facility, room low, room high) for one step of the trace, shelf
    cooling unknown: low is loose surfaces with the shelf loss in liquid,
    high is bound surfaces with it in air. 40 C supply, in-row."""
    it_w = board_w * boards
    bus = busbar_w(it_w, 50.0)
    shelf = curve_loss(it_w + bus)
    if flow_lpm > 0:
        mean = 40.0 + round(rise_c(it_w, flow_lpm), 1) / 2
        lo = surface_watts(mean, "in-row", LOOSE_G)
        hi = surface_watts(mean, "in-row", None)
    else:
        lo = hi = 0.0
    return it_w + bus + shelf, lo + bus, hi + bus + shelf


def case(supply_c, position, g, eta, shelves, volts=50.0, feed="end",
         it_w=IT_FULL_W):
    rise = round(rise_c(it_w), 1)           # the engine's own rounded figure
    mean = supply_c + rise / 2
    surf = surface_watts(mean, position, g)
    bus = busbar_w(it_w, volts, feed)
    shelf = (it_w + bus) * (1 / eta - 1)
    shelf_air = shelf if shelves == "air" else 0.0
    facility = it_w + bus + shelf
    room = surf + bus + shelf_air
    liquid_out = it_w - surf + (shelf - shelf_air)
    return {
        "mean_c": mean, "surface": surf, "busbar": bus, "shelf": shelf,
        "shelf_air": shelf_air, "facility": facility, "room": room,
        "liquid_out": liquid_out, "share": room / facility,
        "closure": facility - liquid_out - room,
    }


CASES = (
    ("Shelves liquid-cooled, 40 C supply, in-row, bound, 50 V end-fed",
     dict(supply_c=40.0, position="in-row", g=None, eta=0.975, shelves="liquid")),
    ("The same, loose coupling (5 W/m2K)",
     dict(supply_c=40.0, position="in-row", g=LOOSE_G, eta=0.975, shelves="liquid")),
    ("Shelves air-cooled at 97.5 %, otherwise the first row",
     dict(supply_c=40.0, position="in-row", g=None, eta=0.975, shelves="air")),
    ("Shelves air-cooled at 96 %, end-of-row, 40 C supply, bound",
     dict(supply_c=40.0, position="end-of-row", g=None, eta=0.96, shelves="air")),
)


def forced_h(v_m_s, ts_c, ta_c, length_m):
    """Flat plate in parallel flow: laminar below Re 5e5, mixed above."""
    tf = (ts_c + ta_c) / 2 + KELVIN
    nu, k, pr = air(tf)
    re = v_m_s * length_m / nu
    if re < 5e5:
        nu_l = 0.664 * re ** 0.5 * pr ** (1 / 3)
    else:
        nu_l = (0.037 * re ** 0.8 - 871) * pr ** (1 / 3)
    return nu_l * k / length_m, re


def pinned() -> dict:
    """Every number the twin's tests compare, unrounded."""
    rise = round(rise_c(IT_FULL_W), 1)
    cells = {}
    for supply in (32.0, 40.0):
        mean = supply + rise / 2
        for name, o, length in (("face", "vertical", RACK_H),
                                ("top", "up", surfaces("in-row")[2][3])):
            for label, g in (("bound", None), ("loose", LOOSE_G)):
                ts, q = skin(mean, ROOM_C, g, o, length, EMISSIVITY)
                cells[f"{supply:g}/{name}/{label}"] = {"skin_c": ts, "flux": q}
    totals = {}
    for supply in (32.0, 40.0):
        mean = supply + rise / 2
        for pos in ("in-row", "end-of-row"):
            for label, g in (("bound", None), ("loose", LOOSE_G)):
                totals[f"{supply:g}/{pos}/{label}"] = surface_watts(mean, pos, g)
    return {
        "it_full_w": IT_FULL_W,
        "rise_c": rise_c(IT_FULL_W),
        "cells": cells,
        "surface_totals": totals,
        "busbar": {
            "end_50": busbar_w(IT_FULL_W, 50.0),
            "middle_50": busbar_w(IT_FULL_W, 50.0, "middle"),
            "end_800": busbar_w(IT_FULL_W, 800.0),
        },
        "shelf_loss": {f"{eta:g}": IT_FULL_W * (1 / eta - 1)
                       for eta in (0.98, 0.975, 0.96)},
        "cases": [case(**kw) for _, kw in CASES],
        "curve_loss": {f"{x:g}": curve_loss(x * SHELF_RATED_W)
                       for x in (0.01, 0.1, 0.25, 0.5, 0.75, 1.0)},
        "steps": [dict(zip(("facility", "room_low", "room_high"),
                           step_range(w, flow))) for _, w, flow in STEPS],
        "steps_35_boards": dict(zip(("facility", "room_low", "room_high"),
                                    step_range(BOARD_FULL_W, FLOW_LPM, 35))),
    }


# --- printing -----------------------------------------------------------------

def main() -> None:
    global RACK_W, RACK_D, RACK_H
    if "--json" in sys.argv:
        json.dump(pinned(), sys.stdout, indent=1)
        print()
        return

    p = print
    p("Air rows against Sutherland viscosity over ideal-gas density (a check")
    p("on the transcription; not used below)")
    p("  T (K)   nu table   nu Sutherland   difference")
    for t, nu, _, _ in AIR:
        s = sutherland_nu(t)
        p(f"  {t:5.0f}   {nu:8.3f}   {s * 1e5:13.3f}   {(nu * 1e-5 / s - 1) * 100:+9.2f} %")

    rise = rise_c(IT_FULL_W)
    p()
    p(f"Engine: {BOARD_FULL_W:,} W x {BOARDS} = {IT_FULL_W:,} W; rise at "
      f"{FLOW_LPM} L/min = {rise:.3f} C, shown as {round(rise, 1)} C")

    p()
    p("Lemma 1. Shelf loss P (1/eta - 1) at the tray load")
    for eta in (0.98, 0.975, 0.965, 0.96):
        p(f"  eta {eta:.3f}   {IT_FULL_W * (1 / eta - 1):9.1f} W")

    p()
    p("Lemma 1, the curve: loss = rated (a + b x + c x^2) through 94 % at 0.1,")
    p("97.5 % at 0.5 and 97.5 % at 1.0 of 300 kW")
    p("  load fraction   loss W    efficiency")
    for x in (0.01, 0.1, 0.25, 0.5, 0.75, 1.0):
        out = x * SHELF_RATED_W
        loss = curve_loss(out)
        p(f"  {x:13.2f}   {loss:7.1f}   {out / (out + loss) * 100:6.2f} %")

    p()
    p("Correlations at the two mean coolant temperatures (skin at coolant)")
    p("  mean C   Ra face     h face   Ra top      h top   h rad")
    top_l = surfaces("in-row")[2][3]
    for supply in (32.0, 40.0):
        m = supply + round(rise, 1) / 2
        p(f"  {m:6.2f}   {rayleigh(m, ROOM_C, RACK_H):.3e}   "
          f"{h_vertical(m, ROOM_C, RACK_H):5.3f}   "
          f"{rayleigh(m, ROOM_C, top_l):.3e}   {h_up(m, ROOM_C, top_l):5.3f}   "
          f"{h_rad(m, ROOM_C, EMISSIVITY):5.3f}")
    p(f"  (top length = area / perimeter = {top_l:.3f} m)")

    def worked(mean_of, top_length, title):
        p()
        p(title)
        p("  supply / mean      face bound       top bound        "
          "face loose (skin)        top loose (skin)")
        for supply in (32.0, 40.0):
            m = mean_of(supply)
            row = f"  {supply:4.0f} / {m:5.2f}  "
            for o, length, area in (("vertical", RACK_H, RACK_W * RACK_H),
                                    ("up", top_length, RACK_W * RACK_D)):
                _, q = skin(m, ROOM_C, None, o, length, EMISSIVITY)
                row += f"  {q:6.1f} W/m2 {q * area:4.0f} W"
            for o, length, area in (("vertical", RACK_H, RACK_W * RACK_H),
                                    ("up", top_length, RACK_W * RACK_D)):
                ts, q = skin(m, ROOM_C, LOOSE_G, o, length, EMISSIVITY)
                row += f"  {q:5.1f} W/m2 {q * area:3.0f} W ({ts:5.2f} C)"
            p(row)

    worked(lambda s: s + round(rise, 1) / 2, top_l,
           "Worked values (25 C room, emissivity 0.9, engine rise, top length A/P)")
    worked(lambda s: s + 5.15, 0.4,
           "The catalog item's own inputs (mean = supply + 5.15, top length 0.4 m)")

    p()
    p("Surface totals, W")
    p("  supply   position      bound    loose")
    for supply in (32.0, 40.0):
        m = supply + round(rise, 1) / 2
        for pos in ("in-row", "end-of-row"):
            p(f"  {supply:4.0f}     {pos:11s}  {surface_watts(m, pos, None):7.1f}  "
              f"{surface_watts(m, pos, LOOSE_G):7.1f}")

    p()
    p("Lemma 2. Loss against coupling G, face, 40 C supply (W/m2, skin C)")
    m = 40.0 + round(rise, 1) / 2
    for g in (1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 200.0, 1000.0, None):
        ts, q = skin(m, ROOM_C, g, "vertical", RACK_H, EMISSIVITY)
        p(f"  G {'inf' if g is None else format(g, 'g'):>5}   {q:7.2f}   {ts:6.3f}")

    p()
    p("Lemma 3. Busbar, 20 micro-ohm, 36 taps")
    n = BUS_TAPS
    p(f"  end-fed factor (N+1)(2N+1)/(6N^2) = {(n + 1) * (2 * n + 1) / (6 * n * n):.5f}")
    h = n // 2
    p(f"  middle-fed factor                 = {(h + 1) * (2 * h + 1) / (6 * h * h) / 4:.5f}")
    p(f"  50 V: {IT_FULL_W / 50:,.1f} A; end-fed {busbar_w(IT_FULL_W, 50.0):.2f} W "
      f"(by segments {busbar_by_segments(IT_FULL_W, 50.0):.2f} W); "
      f"middle-fed {busbar_w(IT_FULL_W, 50.0, 'middle'):.2f} W")
    p(f"  54 V: end-fed {busbar_w(IT_FULL_W, 54.0):.2f} W")
    p(f"  800 V: {IT_FULL_W / 800:,.2f} A; end-fed {busbar_w(IT_FULL_W, 800.0):.3f} W")
    p(f"  copper, 1.68e-8 ohm m, 2 m, 1,000 mm2: {1.68e-8 * 2 / 1000e-6 * 1e6:.1f} micro-ohm")

    p()
    p("Lemma 4. Coolant rise with the bound surface loss taken out")
    surf = surface_watts(40.0 + round(rise, 1) / 2, "end-of-row", None)
    p(f"  {rise:.4f} C -> {rise_c(IT_FULL_W - surf):.4f} C "
      f"({surf:.0f} W of {IT_FULL_W:,} W, {surf / IT_FULL_W * 100:.2f} %); "
      f"both show as {round(rise, 1)} C")

    p()
    p("The four cases, full load")
    p("  surface   busbar    shelf   to room   facility   share   closes to")
    for name, kw in CASES:
        c = case(**kw)
        p(f"  {c['surface']:7.1f}  {c['busbar']:7.1f}  {c['shelf']:7.1f}  "
          f"{c['room']:8.1f}  {c['facility']:9.1f}  {c['share'] * 100:5.2f} %  "
          f"{c['closure']:+.1e}   {name}")

    p()
    p("The trace (shelf cooling unknown, 40 C supply, in-row, 25 C room)")
    p("  phase      tray W    facility W   to room, low   to room, high")
    for name, w, flow in STEPS:
        fac, lo, hi = step_range(w, flow)
        p(f"  {name:8s}  {w * BOARDS:7,d}   {fac:10.1f}   {lo:12.1f}   {hi:13.1f}")
    fac, lo, hi = step_range(BOARD_FULL_W, FLOW_LPM, 35)
    p(f"  35 boards {BOARD_FULL_W * 35:7,d}   {fac:10.1f}   {lo:12.1f}   {hi:13.1f}")

    p()
    p("Sensitivities, first case (bound, in-row, 40 C supply): surface W")
    m = 40.0 + round(rise, 1) / 2
    p(f"  emissivity 0.9  {surface_watts(m, 'in-row', None):7.1f}")
    p(f"  emissivity 0.15 {surface_watts(m, 'in-row', None, eps=0.15):7.1f}")
    p(f"  room 20 C       {surface_watts(m, 'in-row', None, room_c=20.0):7.1f}")
    p(f"  room 30 C       {surface_watts(m, 'in-row', None, room_c=30.0):7.1f}")
    keep = RACK_W, RACK_D, RACK_H
    RACK_W, RACK_D, RACK_H = 0.75, 1.2, 2.286
    p(f"  IR7044 outline (750 x 1200 x 2286 mm), in-row    "
      f"{surface_watts(m, 'in-row', None):7.1f}")
    p(f"  IR7044 outline, end-of-row                        "
      f"{surface_watts(m, 'end-of-row', None):7.1f}")
    RACK_W, RACK_D, RACK_H = keep

    p()
    p("Moving air: a 0.6 m wide face at the 40 C bound, air along it")
    hn = h_vertical(m, ROOM_C, RACK_H)
    hr = h_rad(m, ROOM_C, EMISSIVITY)
    p(f"  still air: h_c {hn:.2f}, h_r {hr:.2f} W/m2K")
    p("  m/s    Re        h forced   h combined   face loss factor")
    for v in (0.5, 1.0, 2.0, 3.0):
        hf, re = forced_h(v, m, ROOM_C, RACK_W)
        hm = (hf ** 3 + hn ** 3) ** (1 / 3)
        p(f"  {v:3.1f}   {re:8.0f}   {hf:6.2f}     {hm:6.2f}       "
          f"{(hm + hr) / (hn + hr):.2f}")

    p()
    p("A return manifold on its own: 2 m tall, 80 mm across, at supply + rise")
    area = math.pi * 0.08 * 2.0
    t_ret = 40.0 + round(rise, 1)
    for eps in (0.9, 0.15):
        q = loss_flux(t_ret, ROOM_C, "vertical", 2.0, eps)
        p(f"  {t_ret:.1f} C, emissivity {eps}: {q * area:5.1f} W")


if __name__ == "__main__":
    main()
