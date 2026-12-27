#!/usr/bin/env python3
"""Recompute every table in PhysicsCDU/spec_npsh.md (DCI-318), independently.

    python3 tools/cdu_npsh_tables.py            # print the tables
    python3 tools/cdu_npsh_tables.py --check    # the document agrees
    python3 tools/cdu_npsh_tables.py --write    # rewrite its tables
    python3 tools/cdu_npsh_tables.py --json     # the numbers, for the tests

This file shares no code with ``PhysicsCDU/backend/app/npsh.py`` and imports
nothing from the repository: standard library only. Where the backend
interpolates NIST's saturation rows, this uses the Antoine equation; where
the backend reads ``twinkit.fluids`` (a Lagrange polynomial through Dow's
rows), this interpolates the same printed rows linearly; where the backend
has closed forms (the break-off flow, the onset temperature, the air drawn
in, the years to a margin), this scans, steps or integrates. The twin's own
estimates are typed here once, in ``TWIN``, so a changed constant in the
backend shows up as a failed comparison in
``PhysicsCDU/backend/tests/test_npsh.py``, which is the point.

The tables in the document sit between ``<!-- table:NAME -->`` and
``<!-- /table -->`` markers.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DOC = REPO / "PhysicsCDU" / "spec_npsh.md"

G = 9.80665

# --- Read from sources (each typed from the page, not from the backend) -------

#: Antoine equation for water, mmHg and °C, 1 to 100 °C (the DCI-318 spec's
#: constants; the usual 1-100 °C set).
ANTOINE = (8.07131, 1730.63, 233.426)
MMHG_KPA = 101.325 / 760.0

#: Dow, DOWFROST technical data sheet, Form No. 180-01314-1019, page 3:
#: 30 % propylene glycol by volume, (°C, kg/m³).
DOW_30V_DENSITY = ((10.0, 1033.71), (40.0, 1019.56), (65.0, 1004.26),
                   (90.0, 985.77), (120.0, 959.35))
#: Same sheet, 'Typical Freezing and Boiling Points': (wt % glycol, vol %
#: glycol, boiling point °C at 101 kPa).
DOW_BOILING = ((25.0, 24.4, 101.1), (30.0, 29.4, 102.2), (35.0, 34.4, 102.8))

#: Fristam FP/FPX 722, 3,500 rpm, 145 mm impeller: the NPSH REQUIRED curve of
#: curve-book page 40, read off the drawing (gpm, ft). The curve was located
#: by its colour in a 390 dpi rendering and scaled against the page's own
#: axes; reading error about ±0.05 ft.
FRISTAM_722 = ((21, 2.36), (45, 2.96), (50, 3.11), (60, 3.49), (70, 3.92),
               (80, 4.41), (90, 5.01), (100, 5.67), (110, 6.45), (120, 7.29),
               (127, 7.92))
FRISTAM_BEP_GPM = 95.0   # estimate: the page shows no efficiency

# --- The twin's estimates, typed once -----------------------------------------------

TWIN = {
    "flow_nominal_lpm": 340.0,
    "pump_single_flow_lpm": 210.0,
    "pump_parallel_exponent": 0.65,
    "pump_ratio": 3.80,
    "strainer_clean_kpa": 10.0,
    "feed_kpa": 60.0,              # the CDU's whole internal path at 340 L/min
    "branch_kpa": 50.0,            # one bank's branch at 60 L/min
    "bank_design_lpm": 60.0,
    "suction_pipe_kpa": 5.0,
    "npshr_design_m": 2.0,
    "npshr_bep_lpm": 170.0,
    "npshr_floor_share": 0.410,
    "margin_ratio": 1.3,
    "tank_fill_c": 20.0,
    "loop_l": 200.0,
    "vent_area_mm2": 0.8,
    "vent_cd": 0.6,
    "riser_area_cm2": 34.7,
    "gas_bind_fraction": 0.08,
    "loss_per_year": 0.05,
    "fitting_bore_mm": 25.4,
    "fitting_sigma": 2.0,
}
M_WATER, M_GLYCOL = 18.015, 76.09


# --- The fluid and the air ---------------------------------------------------------------

def p_atm(h_m: float) -> float:
    """1976 standard atmosphere, troposphere, kPa."""
    return 101.325 * (1.0 - 2.25577e-5 * h_m) ** 5.25588


def p_water(t_c: float) -> float:
    a, b, c = ANTOINE
    return 10.0 ** (a - b / (c + t_c)) * MMHG_KPA


def glycol_weight_fraction() -> float:
    """30 % by volume, on Dow's own weight-to-volume rows."""
    (w0, v0, _), (w1, v1, _) = DOW_BOILING[1], DOW_BOILING[2]
    return (w0 + (30.0 - v0) * (w1 - w0) / (v1 - v0)) / 100.0


def x_water(weight_glycol: float | None = None) -> float:
    w = glycol_weight_fraction() if weight_glycol is None else weight_glycol
    n_w, n_g = (1.0 - w) / M_WATER, w / M_GLYCOL
    return n_w / (n_w + n_g)


def p_vapour(t_c: float) -> float:
    return x_water() * p_water(t_c)


def activity_coefficient() -> tuple[float, float, float]:
    """Water's activity coefficient in the 30 % by weight solution, from
    Dow's boiling point (102.2 °C at 101.325 kPa), with the printed whole
    degree Fahrenheit as the error bar: (low, value, high)."""
    w, _, t_b = DOW_BOILING[1]
    out = []
    for dt in (+0.28, 0.0, -0.28):
        out.append(101.325 / (x_water(w / 100.0) * p_water(t_b + dt)))
    return out[0], out[1], out[2]


def rho(t_c: float) -> float:
    rows = DOW_30V_DENSITY
    for (t0, r0), (t1, r1) in zip(rows, rows[1:]):
        if t_c <= t1:
            return r0 + (t_c - t0) * (r1 - r0) / (t1 - t0)
    return rows[-1][1]


def rg(t_c: float) -> float:
    return rho(t_c) * G / 1000.0


def rho_air(h_m: float, t_c: float = 20.0) -> float:
    return p_atm(h_m) * 1000.0 / (287.05 * (t_c + 273.15))


# --- The loop --------------------------------------------------------------------------

def strainer_kpa(load: float, flow: float) -> float:
    return load * TWIN["strainer_clean_kpa"] * (flow / TWIN["flow_nominal_lpm"]) ** 2


def suction_loss(load: float, flow: float) -> float:
    return (strainer_kpa(load, flow)
            + TWIN["suction_pipe_kpa"] * (flow / TWIN["flow_nominal_lpm"]) ** 2)


def rack_kpa(flow: float, banks: int) -> float:
    return TWIN["branch_kpa"] * (flow / banks / TWIN["bank_design_lpm"]) ** 2


def pump_head(load: float, flow: float, banks: int) -> float:
    s = (flow / TWIN["flow_nominal_lpm"]) ** 2
    return (strainer_kpa(load, flow)
            + (TWIN["feed_kpa"] - TWIN["strainer_clean_kpa"]) * s
            + rack_kpa(flow, banks))


def reach(load: float, pumps: int, banks: int) -> float:
    """What a loaded strainer leaves of the most the pumps can push."""
    x = ((load - 1.0) * TWIN["strainer_clean_kpa"]
         / (TWIN["feed_kpa"] + rack_kpa(TWIN["flow_nominal_lpm"], banks)))
    d = TWIN["pump_ratio"] / pumps ** 2
    return math.sqrt((1.0 + d) / (1.0 + x + d))


def operating_point(pumps: int, setpoint: float, load: float = 1.0,
                    banks: int = 5) -> tuple[float, float]:
    """(total flow, speed) on the twin's pump law."""
    q_max = (TWIN["pump_single_flow_lpm"] * pumps ** TWIN["pump_parallel_exponent"]
             * reach(load, pumps, banks))
    flow = min(setpoint, q_max)
    return flow, flow / q_max


def tank_gauge(fill_g: float, gas_l: float, loop_l: float, mean_c: float,
               h_m: float = 0.0) -> float:
    """Boyle on the gas, the coolant's expansion from Dow's densities."""
    dv = loop_l * (rho(TWIN["tank_fill_c"]) / rho(mean_c) - 1.0)
    return (fill_g + p_atm(h_m)) * gas_l / (gas_l - dv) - p_atm(h_m)


def tank_gauge_beta(fill_g: float, gas_l: float, loop_l: float, t_c: float,
                    beta: float = 5.0e-4) -> float:
    """The spec's version: a constant expansion coefficient."""
    dv = loop_l * beta * (t_c - 20.0)
    return (fill_g + 101.325) * gas_l / (gas_l - dv) - 101.325


def npsha(p_atm_kpa: float, tank_g: float, loss: float, t_c: float,
          rho_g: float | None = None) -> float:
    return (p_atm_kpa + tank_g - loss - p_vapour(t_c)) / (rho_g or rg(t_c))


# --- What the pumps need ----------------------------------------------------------------

def fit_floor_plus_quadratic(points=FRISTAM_722) -> tuple[float, float, float]:
    """Least squares NPSH = a + b Q²: (a, b, worst residual)."""
    xs = [q * q for q, _ in points]
    ys = [n for _, n in points]
    m = len(xs)
    sx, sy = sum(xs), sum(ys)
    sxx = sum(x * x for x in xs)
    sxy = sum(x * y for x, y in zip(xs, ys))
    b = (m * sxy - sx * sy) / (m * sxx - sx * sx)
    a = (sy - b * sx) / m
    worst = max(abs(a + b * x - y) for x, y in zip(xs, ys))
    return a, b, worst


def fit_pure_quadratic(points=FRISTAM_722) -> tuple[float, float]:
    """Least squares NPSH = b Q² through the origin: (b, worst residual)."""
    xs = [q * q for q, _ in points]
    ys = [n for _, n in points]
    b = sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs)
    return b, max(abs(b * x - y) for x, y in zip(xs, ys))


def floor_share() -> float:
    a, b, _ = fit_floor_plus_quadratic()
    return a / (a + b * FRISTAM_BEP_GPM ** 2)


def npshr_bep() -> float:
    f = TWIN["npshr_floor_share"]
    q3, n3 = operating_point(3, TWIN["flow_nominal_lpm"])
    x = (q3 / 3.0) / TWIN["npshr_bep_lpm"]
    return TWIN["npshr_design_m"] / (f * n3 * n3 + (1.0 - f) * x * x)


def npshr(pump_lpm: float, speed: float) -> float:
    f = TWIN["npshr_floor_share"]
    x = pump_lpm / TWIN["npshr_bep_lpm"]
    return npshr_bep() * (f * speed ** 2 + (1.0 - f) * x * x)


def npshr_quadratic(pump_lpm: float) -> float:
    return TWIN["npshr_design_m"] * (pump_lpm / (TWIN["flow_nominal_lpm"] / 3.0)) ** 2


# --- Numerical counterparts of the backend's closed forms -----------------------------

def onset_scan(p_atm_kpa: float, tank_g: float, loss: float, need: float,
               ratio: float) -> float | None:
    """First temperature, in 0.01 K steps from 10 °C, at which the margin is
    gone. None if it holds to 100 °C or is gone at 10 °C."""
    t = 10.0
    if npsha(p_atm_kpa, tank_g, loss, t) <= ratio * need:
        return None
    while t <= 100.0:
        if npsha(p_atm_kpa, tank_g, loss, t) <= ratio * need:
            return t
        t += 0.01
    return None


def breakoff_flow(*, h_m: float, tank_g: float, load: float, t_c: float,
                  pumps: int, speed: float, banks: int = 5,
                  discharge: bool = False) -> float:
    """Largest total flow at which NPSH available still covers NPSH3, by
    bisection on the flow itself (the backend solves a quadratic)."""
    def margin(q: float) -> float:
        tee = p_atm(h_m) + tank_g
        inlet = tee - (pump_head(load, q, banks) if discharge
                       else suction_loss(load, q))
        return (inlet - p_vapour(t_c)) / rg(t_c) - npshr(q / pumps, speed)

    lo, hi = 0.0, 2000.0
    if margin(lo) <= 0.0:
        return 0.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if margin(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return lo


def air_ingress(t_s: float, h_m: float, tank_g: float, top_m: float,
                mean_c: float, compressible: bool = False,
                dt: float = 0.02) -> tuple[float, float]:
    """(litres of air after t_s, seconds to drain the columns), by Euler
    steps on the liquid surface. ``compressible`` uses the isentropic
    subsonic nozzle flow instead of the incompressible orifice."""
    a_r = TWIN["riser_area_cm2"] / 1.0e4
    area = TWIN["vent_area_mm2"] / 1.0e6
    cd = TWIN["vent_cd"]
    p_room = p_atm(h_m) * 1000.0
    r_air = rho_air(h_m)
    rho_l = rho(mean_c)
    u = top_m - tank_g / rg(mean_c)
    if u <= 0.0:
        return 0.0, 0.0
    t, drained, air = 0.0, None, 0.0
    while t < 600.0 and drained is None:
        dp = rho_l * G * u
        if compressible:
            k = 1.4
            pr = max((p_room - dp) / p_room, 0.5283)
            mdot = cd * area * p_room * math.sqrt(
                2.0 * k / ((k - 1.0) * 287.05 * 293.15)
                * (pr ** (2.0 / k) - pr ** ((k + 1.0) / k)))
            q = mdot / r_air
        else:
            q = cd * area * math.sqrt(2.0 * dp / r_air)
        step = min(q * dt, u * a_r)
        if t < t_s:
            air += step
        u -= step / a_r
        t += dt
        if u <= 1.0e-7:
            drained = t
    return air * 1000.0, (drained if drained is not None else float("nan"))


def years_to_margin(*, h_m: float, load: float, ret_c: float, need: float,
                    ratio: float, lam: float, fill_g: float = 150.0,
                    gas_l: float = 25.0) -> float | None:
    """Step the gas charge down a day at a time until the margin is lost.
    None if it is still there with the gas gone."""
    flow = TWIN["flow_nominal_lpm"]
    loss = suction_loss(load, flow)
    p_room = p_atm(h_m)
    abs0 = p_room + tank_gauge(fill_g, gas_l, TWIN["loop_l"], ret_c - 5.0, h_m)
    if npsha(p_room, 0.0, loss, ret_c) >= ratio * need:
        return None
    day = 1.0 / 365.25
    t = 0.0
    while t < 500.0:
        gauge = abs0 * math.exp(-lam * t) - p_room
        if npsha(p_room, gauge, loss, ret_c) <= ratio * need:
            return t
        t += day
    return None


# --- The numbers ------------------------------------------------------------------------

SPEC_CASES = (
    # id, altitude m, tank kPa g, strainer load, return °C, pumps,
    # the spec's NPSHa m, the spec's ratio
    ("design", 0.0, 150.0, 1.0, 42.0, 3, 22.9, 11.5),
    ("warm-altitude", 1600.0, 150.0, 1.0, 55.0, 3, 20.5, 10.2),
    ("charge-lost-clean", 1600.0, 0.0, 1.0, 55.0, 3, 5.4, 2.7),
    ("charge-lost-loaded", 1600.0, 0.0, 4.0, 55.0, 3, 2.4, 1.22),
    ("charge-lost-loaded-pump", 1600.0, 0.0, 4.0, 55.0, 2, 2.4, 0.54),
    ("charge-lost-sea-pump", 0.0, 0.0, 4.0, 55.0, 2, 4.2, 0.94),
    ("charge-kept-pump", 1600.0, 150.0, 4.0, 55.0, 2, 17.5, 3.9),
)


def numbers() -> dict:
    nominal = TWIN["flow_nominal_lpm"]
    out: dict = {}
    cases = []
    for cid, h, tank, load, t, pumps, spec_a, spec_r in SPEC_CASES:
        loss = suction_loss(load, nominal)
        a = npsha(p_atm(h), tank, loss, t)
        a_spec_rho = npsha(p_atm(h), tank, loss, t, rho_g=9.98)
        flow, speed = operating_point(pumps, nominal)
        need = npshr(flow / pumps, speed)
        need_spec = npshr_quadratic(nominal / pumps)
        cases.append({
            "id": cid, "pAtmKpa": p_atm(h), "suctionLossKpa": loss,
            "npshaM": a, "npshaSpecRhoM": a_spec_rho, "specNpshaM": spec_a,
            "npshrSpecM": need_spec, "ratioSpec": a / need_spec,
            "specRatio": spec_r, "pumpLpm": flow / pumps, "speed": speed,
            "npshrM": need, "ratio": a / need,
        })
    out["cases"] = cases

    p16 = p_atm(1600.0)
    loaded, clean = suction_loss(4.0, nominal), suction_loss(1.0, nominal)
    f2, n2 = operating_point(2, nominal)
    out["onsets"] = [
        {"id": "loaded-cavitation", "spec": 61.0,
         "onsetC": onset_scan(p16, 0.0, loaded, 2.0, 1.0)},
        {"id": "loaded-margin", "spec": 52.0,
         "onsetC": onset_scan(p16, 0.0, loaded, 2.0, 1.3)},
        {"id": "clean-margin", "spec": 80.0,
         "onsetC": onset_scan(p16, 0.0, clean, 2.0, 1.3)},
        {"id": "pump-failed-quadratic", "spec": None,
         "onsetC": onset_scan(p16, 0.0, loaded, npshr_quadratic(nominal / 2), 1.0)},
        {"id": "pump-failed-measured", "spec": None,
         "onsetC": onset_scan(p16, 0.0, loaded, npshr(f2 / 2, n2), 1.0)},
    ]

    out["vapour"] = [{"tC": t, "waterKpa": p_water(t), "raoultKpa": p_vapour(t)}
                     for t in (42.0, 55.0, 60.0, 70.0)]
    out["xWater"] = x_water()
    out["glycolWeightFraction"] = glycol_weight_fraction()
    out["activity"] = list(activity_coefficient())

    out["tank"] = [
        {"gasL": gas, "loopL": loop,
         "gaugeKpa": [tank_gauge(150.0, gas, loop, t) for t in (32.0, 42.0, 55.0)],
         "betaKpa": [tank_gauge_beta(150.0, gas, loop, t) for t in (32.0, 42.0, 55.0)]}
        for gas in (25.0, 12.0) for loop in (150.0, TWIN["loop_l"])]

    head = pump_head(1.0, nominal, 5)
    out["pumpHeadKpa"] = head
    out["placement"] = {
        "suction150": 101.325 + 150.0 - clean,
        "discharge150Twin": 101.325 + 150.0 - head,
        "discharge150Spec": 101.325 + 150.0 - 250.0 - clean,
        "discharge300Spec": 101.325 + 300.0 - 250.0 - clean,
        "discharge50Twin": 101.325 + 50.0 - head,
    }

    a, b, worst = fit_floor_plus_quadratic()
    b0, worst0 = fit_pure_quadratic()
    pts = dict(FRISTAM_722)
    out["curve"] = {
        "floorFt": a, "quadFtPerGpm2": b, "worstResidualFt": worst,
        "pureQuadWorstResidualFt": worst0, "pureQuadFtPerGpm2": b0,
        "floorShare": floor_share(),
        "growth60to90": pts[90] / pts[60], "quadraticGrowth": 1.5 ** 2,
    }
    out["npshrBepM"] = npshr_bep()

    survivors = []
    for installed in (3, 2):
        for alive in range(installed, 0, -1):
            flow, speed = operating_point(alive, nominal)
            survivors.append({
                "installed": installed, "running": alive,
                "pumpLpm": flow / alive, "speed": speed,
                "npshrM": npshr(flow / alive, speed),
                "npshrQuadraticM": npshr_quadratic(flow / alive)})
    out["survivors"] = survivors

    # Monotone in the number of failed pumps, over setpoints and strainers.
    worst_step = math.inf
    for setpoint in range(200, 401, 20):
        for load in (1.0, 2.0, 4.0, 8.0, 20.0):
            for banks in (1, 3, 5, 6):
                needs = []
                for alive in (3, 2, 1):
                    flow, speed = operating_point(alive, float(setpoint), load, banks)
                    needs.append(npshr(flow / alive, speed))
                worst_step = min(worst_step, needs[1] - needs[0], needs[2] - needs[1])
    out["monotoneWorstStepM"] = worst_step

    out["highPoint"] = [
        {"id": "charged-sea", "aboveRoomKpa": 150.0 - rg(45.0) * 2.5},
        {"id": "lost-sea", "aboveRoomKpa": -rg(45.0) * 2.5},
        {"id": "lost-1600", "aboveRoomKpa": -rg(45.0) * 2.5},
    ]

    q_bank = TWIN["bank_design_lpm"]

    def first_height(loss: float, need: float, branch: float) -> float:
        area = math.pi / 4.0 * (TWIN["fitting_bore_mm"] / 1000.0) ** 2
        v = branch / 60000.0 / area
        vh = 0.5 * rho(55.0) * v * v / 1000.0
        return (loss + need * rg(55.0) - TWIN["fitting_sigma"] * vh) / rg(55.0)

    q3, n3 = operating_point(3, nominal)
    out["fittings"] = [
        {"id": "clean", "heightM": first_height(clean, 2.0, q_bank)},
        {"id": "loaded", "heightM": first_height(loaded, 2.0, q_bank)},
        {"id": "clean-60pct",
         "heightM": first_height(suction_loss(1.0, 0.6 * nominal),
                                 npshr(0.6 * nominal / 3.0, 0.6 * n3),
                                 0.6 * q_bank)},
    ]

    ingress = []
    for h in (0.0, 1600.0):
        for t in (30.0, 60.0, 120.0, 300.0):
            litres, drain = air_ingress(t, h, 0.0, 2.5, 45.0)
            comp, _ = air_ingress(t, h, 0.0, 2.5, 45.0, compressible=True)
            frac = litres / TWIN["loop_l"]
            ingress.append({
                "altitudeM": h, "stopS": t, "airL": litres, "drainS": drain,
                "compressibleAirL": comp, "loopGasPct": 100.0 * frac,
                "headFactor": max(0.0, 1.0 - frac / TWIN["gas_bind_fraction"])})
    out["ingress"] = ingress

    forecast = []
    for fid, h, load, t, need in (
            ("design", 0.0, 1.0, 42.0, 2.0),
            ("hard", 1600.0, 4.0, 55.0, 2.0),
            ("hard-pump-failed", 1600.0, 4.0, 55.0, npshr(f2 / 2, n2))):
        forecast.append({"id": fid, "years": [
            years_to_margin(h_m=h, load=load, ret_c=t, need=need,
                            ratio=TWIN["margin_ratio"], lam=lam)
            for lam in (0.02, 0.05, 0.10)]})
    out["forecast"] = forecast

    # The guided scenario's last state, rebuilt: 1,600 m, charge lost,
    # strainer at 4x, two pumps, the return the engine reports.
    flow, speed = operating_point(2, nominal, load=4.0, banks=5)
    out["scenario"] = {
        "demandLpm": flow,
        "breakoffLpm": breakoff_flow(h_m=1600.0, tank_g=0.0, load=4.0,
                                     t_c=54.94, pumps=2, speed=speed),
        "discharge50Lpm": breakoff_flow(h_m=1600.0, tank_g=59.26, load=1.0,
                                        t_c=41.6, pumps=2, speed=1.0,
                                        discharge=True),
    }
    return out


# --- The document's tables ----------------------------------------------------------------

def _f(x: float | None, n: int = 1) -> str:
    return "none" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{n}f}"


def tables(n: dict) -> dict[str, str]:
    t: dict[str, str] = {}
    rows = ["| Case | p_atm kPa | Suction loss kPa | NPSHa m (spec) | NPSHr m, flow² (spec ratio) "
            "| Ratio, flow² | Per pump L/min at speed | NPSHr m, measured shape | Ratio |",
            "|---|---|---|---|---|---|---|---|---|"]
    for c in n["cases"]:
        rows.append(
            f"| {c['id']} | {c['pAtmKpa']:.1f} | {c['suctionLossKpa']:.0f} "
            f"| {c['npshaM']:.2f} ({c['specNpshaM']}) | {c['npshrSpecM']:.2f} ({c['specRatio']}) "
            f"| {c['ratioSpec']:.2f} | {c['pumpLpm']:.1f} at {100 * c['speed']:.0f}% "
            f"| {c['npshrM']:.2f} | {c['ratio']:.2f} |")
    t["cases"] = "\n".join(rows)

    rows = ["| Condition | Onset °C | Spec |", "|---|---|---|"]
    for o in n["onsets"]:
        rows.append(f"| {o['id']} | {_f(o['onsetC'])} | {o['spec'] if o['spec'] else 'none'} |")
    t["onsets"] = "\n".join(rows)

    rows = ["| T °C | Water (Antoine) kPa | Coolant (Raoult) kPa |", "|---|---|---|"]
    for v in n["vapour"]:
        rows.append(f"| {v['tC']:.0f} | {v['waterKpa']:.2f} | {v['raoultKpa']:.2f} |")
    t["vapour"] = "\n".join(rows)

    rows = ["| Gas L | Loop L | 32 °C | 42 °C | 55 °C | Spec's β = 5e-4 /K |", "|---|---|---|---|---|---|"]
    for r in n["tank"]:
        g, b = r["gaugeKpa"], r["betaKpa"]
        rows.append(f"| {r['gasL']:.0f} | {r['loopL']:.0f} | {g[0]:.1f} | {g[1]:.1f} | {g[2]:.1f} "
                    f"| {b[0]:.0f}, {b[1]:.0f}, {b[2]:.0f} |")
    t["tank"] = "\n".join(rows)

    p = n["placement"]
    t["placement"] = "\n".join([
        "| Tank | Pump head kPa | Pump inlet kPa abs |", "|---|---|---|",
        f"| Suction side, 150 kPa | {n['pumpHeadKpa']:.1f} | {p['suction150']:.1f} |",
        f"| Discharge side, 150 kPa, the twin's head | {n['pumpHeadKpa']:.1f} | {p['discharge150Twin']:.1f} |",
        f"| Discharge side, 150 kPa, the spec's head | 250.0 | {p['discharge150Spec']:.1f} |",
        f"| Discharge side, 300 kPa, the spec's head | 250.0 | {p['discharge300Spec']:.1f} |",
        f"| Discharge side, 50 kPa, the twin's head | {n['pumpHeadKpa']:.1f} | {p['discharge50Twin']:.1f} |",
    ])

    c = n["curve"]
    t["curve"] = "\n".join([
        "| Quantity | Value |", "|---|---|",
        f"| Floor a, ft | {c['floorFt']:.2f} |",
        f"| Quadratic b, ft/gpm² | {c['quadFtPerGpm2']:.2e} |",
        f"| Worst residual of a + bQ², ft | {c['worstResidualFt']:.2f} |",
        f"| Worst residual of bQ² alone, ft | {c['pureQuadWorstResidualFt']:.2f} |",
        f"| Growth from 60 to 90 gpm, measured | {c['growth60to90']:.2f} |",
        f"| Growth from 60 to 90 gpm, flow² | {c['quadraticGrowth']:.2f} |",
        f"| Floor share at 95 gpm | {c['floorShare']:.3f} |",
    ])

    rows = ["| Installed | Running | Per pump L/min | Speed % | NPSHr m | Flow² law m |", "|---|---|---|---|---|---|"]
    for s in n["survivors"]:
        rows.append(f"| {s['installed']} | {s['running']} | {s['pumpLpm']:.1f} | {100 * s['speed']:.1f} "
                    f"| {s['npshrM']:.2f} | {s['npshrQuadraticM']:.2f} |")
    t["survivors"] = "\n".join(rows)

    rows = ["| Case | Top of rack against the room, kPa |", "|---|---|"]
    for h in n["highPoint"]:
        rows.append(f"| {h['id']} | {h['aboveRoomKpa']:+.1f} |")
    t["high-point"] = "\n".join(rows)

    rows = ["| Case | Height above the tee at which a fitting goes first, m |", "|---|---|"]
    for f in n["fittings"]:
        rows.append(f"| {f['id']} | {f['heightM']:.2f} |")
    t["fittings"] = "\n".join(rows)

    rows = ["| Altitude m | Stop s | Air L | Compressible flow, L | Share of the loop % | Head left, mixed |",
            "|---|---|---|---|---|---|"]
    for i in n["ingress"]:
        rows.append(f"| {i['altitudeM']:.0f} | {i['stopS']:.0f} | {i['airL']:.2f} | {i['compressibleAirL']:.2f} "
                    f"| {i['loopGasPct']:.2f} | {i['headFactor']:.2f} |")
    t["ingress"] = "\n".join(rows)

    rows = ["| Case | 2 %/year | 5 %/year | 10 %/year |", "|---|---|---|---|"]
    for f in n["forecast"]:
        y = f["years"]
        rows.append(f"| {f['id']} | {_f(y[0])} | {_f(y[1])} | {_f(y[2])} |")
    t["forecast"] = "\n".join(rows)
    return t


BLOCK = re.compile(r"(<!-- table:([a-z0-9-]+) -->\n)((?:(?!<!-- ).)*?)(\n?<!-- /table -->)", re.S)


def check(text: str, made: dict[str, str]) -> list[str]:
    problems, seen = [], set()
    for m in BLOCK.finditer(text):
        name = m.group(2)
        seen.add(name)
        if name not in made:
            problems.append(f"unknown table {name!r} in the document")
        elif m.group(3).strip() != made[name].strip():
            problems.append(f"table {name!r} differs from what this script computes")
    problems += [f"table {name!r} is not in the document" for name in made if name not in seen]
    return problems


def write(text: str, made: dict[str, str]) -> str:
    return BLOCK.sub(lambda m: m.group(1) + made.get(m.group(2), m.group(3)) + "\n<!-- /table -->", text)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    n = numbers()
    if args.json:
        json.dump(n, sys.stdout, indent=1)
        print()
        return 0
    made = tables(n)
    if args.check or args.write:
        text = DOC.read_text(encoding="utf-8")
        if args.write:
            DOC.write_text(write(text, made), encoding="utf-8")
            text = DOC.read_text(encoding="utf-8")
        problems = check(text, made)
        for p in problems:
            print(p)
        print("spec_npsh.md: " + ("tables agree" if not problems else f"{len(problems)} problem(s)"))
        return 1 if problems else 0
    for name, body in made.items():
        print(f"## {name}\n\n{body}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
