#!/usr/bin/env python3
"""Recompute every table in PhysicsCDU/spec_ride_through.md (DCI-108).

    PhysicsCDU/backend/.venv/bin/python tools/cdu_ridethrough_tables.py           # print the tables
    PhysicsCDU/backend/.venv/bin/python tools/cdu_ridethrough_tables.py --check   # the document agrees
    PhysicsCDU/backend/.venv/bin/python tools/cdu_ridethrough_tables.py --write   # rewrite its tables

Each number is produced three ways and the three are printed side by side:

1. a closed form from ``PhysicsCDU/backend/app/ridethrough.py``;
2. a 50 ms explicit-Euler simulation of the two-node equations, written out
   in this file and sharing no code with (1) or (3);
3. the twin's own engine, run on the ``standard`` preset with a
   ``chiller-trip`` or ``utility-loss`` event (1 s ticks).

The constants are read from the twin's ``constants.py`` so the tables follow
them. The tables in the document sit between ``<!-- table:NAME -->`` and
``<!-- /table -->`` markers; ``--check`` fails if any differs from what this
script computes, and ``PhysicsCDU/backend/tests/test_ridethrough.py`` runs
that check.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO / "PhysicsCDU" / "backend"), str(REPO)]

from app import ridethrough as rt  # noqa: E402
from app.constants import value as C  # noqa: E402
from app.engine import simulate  # noqa: E402
from app.models import Scenario  # noqa: E402

DOC = REPO / "PhysicsCDU" / "spec_ride_through.md"
DT = 0.05            # s, the independent simulation's step
TRIP_AT = 120        # s into an engine run: the loop has settled by then
VOLUMES = [0.25, 0.5, 1.0, 2.0, 5.0]   # m³
RESTARTS = [300, 600, 900]             # s

# --- The standard rack at full load, from the twin's constants ---------------
BANKS = 5
Q = BANKS * C("group_kw")                                   # kW
C_LOOP = (C("loop_volume_l") * C("rho_pg25") * C("cp_pg25")
          + C("hx_metal_kg") * C("c_steel"))                # kJ/K
C_S = C("flow_nominal_lpm") / 60.0 * C("rho_pg25") * C("cp_pg25")   # kW/K
C_P = C("hx_rated_kw") / C("fac_design_dt_c")               # kW/K, valve open
RHO_C_W = C("rho_water") * C("cp_water")                    # kJ/(L·K)
T_SET = 32.0
T_F0 = 17.0
R = C("r_chip_k_per_kw")
TARGET = C("chip_target_c")
TRIP = C("chip_trip_c")
RATED = C("c7000_max_facility_c")
P_IDLE = Q * C("group_idle_fraction")
P_FLOOR = Q * C("cap_floor")
A_SI = 1.0 / (2.0 * C_S) + R / BANKS     # K of silicon above supply per kW


def _effectiveness(ntu: float, cr: float) -> float:
    x = math.exp(-ntu * (1.0 - cr))
    return (1.0 - x) / (1.0 - cr * x)


# Wide-open transfer rate ε·C_min at the design flows, written out here.
G = _effectiveness(C("hx_ua0_kw_per_k") / C_S, C_S / C_P) * C_S


def c_fac(v_m3: float) -> float:
    return v_m3 * 1000.0 * RHO_C_W


def ts_max(q: float = Q, limit: float = TARGET) -> float:
    return limit - A_SI * q


# --- (2) The independent simulation ------------------------------------------

def euler(v_m3: float, stop: str) -> tuple[float, float, float]:
    """(time s, supply, facility water) when silicon reaches its target
    (``stop='silicon'``) or the facility water its rated limit
    (``stop='rated'``), at constant full load."""
    cf = c_fac(v_m3)
    ts, tf, t = T_SET, T_F0, 0.0
    limit = ts_max()
    while t < 4.0e4:
        if stop == "silicon" and ts >= limit:
            break
        if stop == "rated" and tf >= RATED:
            break
        q = 0.0
        if cf > 0.0:
            wanted = Q + C_LOOP * (ts - T_SET) / DT      # ideal valve
            q = max(min(wanted, G * (ts + Q / C_S - tf)), 0.0)
            tf += q * DT / cf
        ts += (Q - q) * DT / C_LOOP
        t += DT
    return t, ts, tf


def euler_policy(horizon: float, power_at) -> tuple[float, float | None, float]:
    """Coolant alone, heat chosen each step by ``power_at(ts)``.
    Returns (work in full-load s, first time settled silicon passes the trip
    or None, peak settled silicon). The run ends at the trip: work after it
    is not counted."""
    ts, t, work, trip, peak = T_SET, 0.0, 0.0, None, 0.0
    while t < horizon - 1e-9:
        p = power_at(ts)
        si = ts + A_SI * p
        peak = max(peak, si)
        if si > TRIP:
            trip = t
            break
        work += rt.clock_fraction(p, P_IDLE, Q) * DT
        ts += p * DT / C_LOOP
        t += DT
    return work, trip, peak


# --- (3) The engine ----------------------------------------------------------

def engine(v_m3: float = 0.0, *, tank: str = "mixed", ups=("cdu_pumps", "facility_pumps"),
           action: str = "chiller-trip", restart: float = 600.0,
           policy: str = "hold-target", restore: bool = False, run_s: int = 900):
    events = [{"atS": TRIP_AT, "action": action, "value": restart}]
    if restore:
        events.append({"atS": TRIP_AT + int(restart), "action": "chiller-restore"})
    scenario = Scenario.model_validate({
        "config": {"trayGroups": BANKS, "pumps": 3, "outagePolicy": policy},
        "environment": {"facilityVolumeL": v_m3 * 1000.0, "tank": tank,
                        "ups": list(ups)},
        "durationS": min(TRIP_AT + run_s, 7200),
        "events": events,
    })
    return simulate(scenario)


# --- The tables --------------------------------------------------------------

def _md(header: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def _min(seconds: float) -> str:
    return f"{seconds / 60.0:.2f}"


def table_constants() -> str:
    rows = [
        ["Q", "IT heat, five banks at full load", f"{Q:g} kW"],
        ["C_s", "coolant inventory + plate pack", f"{C_LOOP:.1f} kJ/K"],
        ["ṁc_s", "coolant capacity rate at 340 L/min", f"{C_S:.2f} kW/K"],
        ["ṁc_f", "facility capacity rate, valve wide open", f"{C_P:.2f} kW/K"],
        ["ε", "effectiveness at those rates", f"{G / C_S:.3f}"],
        ["g = ε·C_min", "wide-open transfer rate", f"{G:.2f} kW/K"],
        ["a", "silicon above supply per kW: 1/(2ṁc_s) + R/n", f"{A_SI:.5f} K/kW"],
        ["T_sup,max", "supply at which silicon is at 85 °C, full load", f"{ts_max():.2f} °C"],
        ["T_f,A", "facility water at which the valve is wide open", f"{rt.hold_limit(Q, C_S, G, T_SET):.2f} °C"],
        ["C_bank", "one bank's plates and silicon, τ_chip/R", f"{C('tau_chip_s') / R:g} kJ/K"],
    ]
    return _md(["Symbol", "Meaning", "Value"], rows)


def table_volume() -> str:
    rows = []
    for v in [0.0] + VOLUMES:
        cf = c_fac(v)
        naive = rt.naive_time_to_target(Q, C_LOOP, cf, T_SET, T_F0, T_SET, ts_max(), C_S, G)
        quasi = rt.quasi_steady_time_to_target(Q, C_LOOP, cf, T_SET, T_F0, ts_max(), C_S, G)
        exact = rt.time_to_supply(ts_max(), Q, C_LOOP, cf, T_SET, T_F0, T_SET, C_S, G)
        sim, _, tf_end = euler(v, "silicon")
        _, _, summary = engine(v, run_s=int(exact) + 120)
        tf_text = "none" if v == 0 else f"{tf_end:.1f} °C"
        rows.append([f"{v:g}", _min(naive), _min(quasi), _min(exact), _min(sim),
                     f"{summary.silicon_target_at_s} s ({_min(summary.silicon_target_at_s)})",
                     tf_text])
    return _md(["V_f (m³)", "naive (min)", "corrected (min)", "exact path (min)",
                "50 ms simulation (min)", "engine trace", "T_f at the end"], rows)


def table_rated() -> str:
    rows = []
    for v in VOLUMES:
        cf = c_fac(v)
        exact = rt.time_to_facility(RATED, Q, C_LOOP, cf, T_SET, T_F0, T_SET, C_S, G)
        sim, ts_sim, _ = euler(v, "rated")
        trace, _, summary = engine(v, run_s=int(exact) + 120)
        at = summary.facility_limit_at_s
        rows.append([f"{v:g}", _min(exact), _min(sim), f"{at} s ({_min(at)})",
                     f"{ts_sim:.1f} °C", f"{trace[TRIP_AT + at].sec_supply_c:.1f} °C"])
    return _md(["V_f (m³)", "closed form (min)", "50 ms simulation (min)",
                "engine trace", "supply then (simulation)", "supply then (engine)"], rows)


def table_stratified() -> str:
    rows = []
    for v in [1.0, 2.0]:
        trace, _, mixed = engine(v, run_s=2400)
        # The valve's throttled position at full load on 17 °C water, and so
        # the first pass: every litre leaves at T_f0 and comes back at this.
        t_back = trace[TRIP_AT].fac_return_c
        first_pass = c_fac(v) * (t_back - T_F0) / Q
        s_trace, _, strat = engine(v, tank="stratified", run_s=2400)
        rows.append([
            f"{v:g}", f"{t_back:.1f} °C", f"{first_pass:.0f} s ({_min(first_pass)})",
            f"{mixed.facility_limit_at_s} s", f"{strat.facility_limit_at_s} s",
            f"{mixed.silicon_target_at_s} s", f"{strat.silicon_target_at_s} s",
            f"{s_trace[TRIP_AT].rated_left_s:.0f} s / {s_trace[TRIP_AT].ride_through_s:.0f} s",
        ])
    return _md(["V_f (m³)", "first-pass return", "setpoint held (closed form)",
                "rated limit, mixed", "rated limit, stratified",
                "silicon target, mixed", "silicon target, stratified",
                "stratified read-outs at the stop (rated / silicon)"], rows)


def table_pumps() -> str:
    alone = C_LOOP * (ts_max() - T_SET) / Q
    sim, _, _ = euler(0.0, "silicon")
    _, _, s_alone = engine(2.0, ups=("cdu_pumps",), action="utility-loss", run_s=300)
    c_bank = C("tau_chip_s") / R
    si0 = T_SET + A_SI * Q
    rate = C("group_kw") / c_bank
    to_target = (TARGET - si0) / rate
    to_trip = (TRIP - si0) / rate
    _, _, s_dark = engine(2.0, ups=("facility_pumps",), action="utility-loss", run_s=300)
    rows = [
        ["Facility pumps dark, CDU pumps on the UPS (2 m³ in the building)",
         f"{alone:.1f} s", f"{sim:.1f} s",
         f"{s_alone.silicon_target_at_s} s", "n/a (see the policy table)"],
        ["CDU pumps dark (2 m³ in the building)",
         f"{to_target:.1f} s", "n/a",
         f"{s_dark.silicon_target_at_s} s",
         f"{to_trip:.1f} s closed form, {s_dark.silicon_trip_at_s} s engine"],
    ]
    return _md(["Case", "to 85 °C, closed form", "to 85 °C, 50 ms simulation",
                "to 85 °C, engine", "past the 87 °C trip"], rows)


def _flat(horizon: float) -> tuple[float, bool]:
    def time_at(p: float) -> float:
        return rt.time_to_supply(ts_max(p), p, C_LOOP, 0.0, T_SET, T_F0, T_SET, C_S, G)
    return rt.flat_cap_heat(horizon, P_FLOOR, Q, time_at)


def _glide(horizon: float) -> tuple[float, float]:
    """Best 'flat, then ride the limit down' policy: the flat level, searched
    on a 0.1 kW grid, that does the most work without passing the target."""
    def run(p1: float) -> float:
        work, _trip, peak = euler_policy(
            horizon, lambda ts: max(min(p1, (TARGET - ts) / A_SI), P_FLOOR))
        return work if peak <= TARGET + 1e-6 else 0.0

    start = round(_flat(horizon)[0], 1)
    coarse = [start + 2.0 * i for i in range(int((Q - start) / 2.0) + 1)]
    centre = max(coarse, key=run)
    fine = [round(centre + 0.1 * i, 1) for i in range(-20, 21)
            if start <= centre + 0.1 * i <= Q]
    best = max(fine, key=run)
    return best, run(best)


def table_policy() -> str:
    rows = []
    for horizon in RESTARTS:
        p, feasible = _flat(horizon)
        share = (p - P_IDLE) / (Q - P_IDLE)
        clock = rt.clock_fraction(p, P_IDLE, Q)
        sim_work, _, sim_peak = euler_policy(horizon, lambda ts, _p=p: _p)
        _, _, flat = engine(0.0, restart=horizon, policy="flat-cap", restore=True,
                            run_s=horizon + 60)
        _, _, hold = engine(0.0, restart=horizon, policy="hold-target", restore=True,
                            run_s=horizon + 60)
        outcome = (f"{hold.trips} banks trip, first past 87 °C at {hold.silicon_trip_at_s} s"
                   if hold.tripped else "survives")
        rows.append([
            f"{horizon} s", f"{p:.1f} kW", f"{share:.3f}", f"{clock:.3f}",
            f"{clock * horizon:.0f}", f"{sim_work:.0f} (peak {sim_peak:.1f} °C)",
            f"{flat.work_full_s:.0f}, " + ("trips" if flat.tripped else "survives"),
            f"{hold.work_full_s:.0f}", outcome,
        ])
        assert feasible
    return _md(["Restart time", "Flat cap: heat", "dynamic share", "clock",
                "work, closed form (full-load s)", "work, 50 ms simulation",
                "work, engine flat-cap", "work, engine hold-target",
                "engine hold-target outcome"], rows)


def table_bounds() -> str:
    rows = []
    budget_k = TARGET - T_SET          # K of silicon headroom over the supply
    for horizon in RESTARTS:
        p, _ = _flat(horizon)
        flat_work = rt.clock_fraction(p, P_IDLE, Q) * horizon
        # Ideal 'hold the target': full speed, then exactly the heat that
        # keeps settled silicon on 85 °C, never below the cap floor.
        ideal_work, ideal_trip, ideal_peak = euler_policy(
            horizon, lambda ts: max(min(Q, (TARGET - ts) / A_SI), P_FLOOR))
        ideal = (f"{ideal_work:.0f}, then past 87 °C at {ideal_trip:.0f} s"
                 if ideal_trip is not None
                 else f"{ideal_work:.0f}, survives (peak {ideal_peak:.1f} °C)")
        p1, glide_work = _glide(horizon)
        mean_max = min(C_LOOP * (budget_k - A_SI * P_FLOOR) / horizon, Q)
        bound = rt.clock_fraction(mean_max, P_IDLE, Q) * horizon
        rows.append([
            f"{horizon} s", f"{flat_work:.1f}", ideal,
            f"{glide_work:.1f} (flat at {p1:.1f} kW)", f"{bound:.1f}",
            f"{100.0 * flat_work / bound:.1f}%",
        ])
    return _md(["Restart time", "flat cap", "ideal hold-target (work, outcome)",
                "flat, then ride the limit", "upper bound on any policy",
                "flat cap ÷ bound"], rows)


def table_spec_reactive() -> str:
    """The spec's 'reactive' row, rebuilt: full speed to 85 °C, then at once
    to the floor. The spec's floor heat was 43.6 kW (idle not capped); the
    engine's cap scales the whole bank, so its floor is 30 kW."""
    t1 = C_LOOP * (ts_max() - T_SET) / Q
    rows = []
    for label, floor in (("spec's floor, idle not capped", Q * (C("group_idle_fraction")
                          + (1 - C("group_idle_fraction")) * C("cap_floor"))),
                         ("engine's floor, cap scales the whole bank", P_FLOOR)):
        back_at_target = t1 + C_LOOP * (ts_max(floor) - ts_max()) / floor
        past_trip = t1 + C_LOOP * (ts_max(floor, TRIP) - ts_max()) / floor
        clock = rt.clock_fraction(floor, P_IDLE, Q)
        work = t1 + clock * (min(back_at_target, 600.0) - t1)
        rows.append([label, f"{floor:.1f} kW", f"{t1:.0f} s", f"{back_at_target:.0f} s",
                     f"{past_trip:.0f} s", f"{work:.0f}"])
    return _md(["Floor", "floor heat", "full speed until", "silicon back at 85 °C",
                "silicon past 87 °C", "work to min(that 85 °C time, 600 s)"], rows)


TABLES = {
    "constants": table_constants,
    "volume": table_volume,
    "rated": table_rated,
    "stratified": table_stratified,
    "pumps": table_pumps,
    "policy": table_policy,
    "bounds": table_bounds,
    "spec-reactive": table_spec_reactive,
}

BLOCK = re.compile(r"(<!-- table:([a-z-]+) -->\n)((?:(?!<!-- ).)*?)(\n?<!-- /table -->)", re.S)


def compute() -> dict[str, str]:
    return {name: fn() for name, fn in TABLES.items()}


def check(text: str, tables: dict[str, str]) -> list[str]:
    """Names of tables in ``text`` that are missing or differ."""
    found = {m.group(2): m.group(3) for m in BLOCK.finditer(text)}
    return [name for name, body in tables.items() if found.get(name) != body]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    tables = compute()
    if args.write:
        text = DOC.read_text()
        text = BLOCK.sub(
            lambda m: m.group(1) + tables.get(m.group(2), m.group(3)) + "\n<!-- /table -->", text)
        DOC.write_text(text)
    if args.check or args.write:
        stale = check(DOC.read_text(), tables)
        if stale:
            print(f"{DOC.relative_to(REPO)}: tables out of date or missing: {', '.join(stale)}")
            return 1
        print(f"{DOC.relative_to(REPO)}: {len(tables)} tables agree with this script")
        return 0
    for name, body in tables.items():
        print(f"\n## {name}\n\n{body}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
