"""Ride-through when the chillers stop (DCI-108).

The derivation is ``PhysicsCDU/spec_ride_through.md``; its tables come from
``tools/cdu_ridethrough_tables.py``. These tests hold the engine to the closed
forms, the closed forms to the published tables, and the document to the
script.

As elsewhere in this twin, the physical constants a check rebuilds a quantity
with are literals written here, not ``C(...)``: a test that divides the
engine's algebra back out with the engine's own numbers cannot fail.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path

import pytest

import app.ridethrough as rt
from app.engine import simulate
from app.models import Scenario
from app.validation import validate
from tests.test_engine import assert_heat_balance
from twinkit.testing import assert_engine_is_pure

REPO = Path(__file__).resolve().parents[3]
TRIP_AT = 120                      # s: the loop has settled by then

# Literals (see the module docstring).
Q_KW = 200.0                       # five 40 kW banks at full load
# The coolant at the 32 °C design supply, from Dow's 30 % propylene glycol
# table (Form No. 180-01314-1019) through its rows: 1.023783 kg/L and
# 3.881013 kJ/(kg·K), 3.97331 kJ/(L·K). The closed forms hold the coolant's
# properties fixed at this point; the engine reads them every tick, so the
# two drift apart by the 0.4 % its heat capacity gains from 32 to 65 °C.
COOLANT_KJ_PER_L_K = 1.023783 * 3.881013
LOOP_KJ_PER_K = 200 * COOLANT_KJ_PER_L_K + 40 * 0.5     # 814.7
C_S = 340 / 60.0 * COOLANT_KJ_PER_L_K                   # kW/K, coolant
C_P = 220.0 / 6.0                  # kW/K, facility branch wide open
WATER_KJ_PER_L_K = 0.998 * 4.186
T_SET, T_F0 = 32.0, 17.0
A_SI = 1.0 / (2.0 * C_S) + 0.5 / 5     # K of silicon above supply per kW
TARGET, TRIP, RATED = 85.0, 87.0, 40.0


def _g() -> float:
    ntu, cr = 47.4 / C_S, C_S / C_P
    x = math.exp(-ntu * (1.0 - cr))
    return (1.0 - x) / (1.0 - cr * x) * C_S


G = _g()
TS_MAX = TARGET - A_SI * Q_KW


def outage(v_m3: float = 0.0, *, tank: str = "mixed", ups=("cdu_pumps", "facility_pumps"),
           action: str = "chiller-trip", restart: float | None = 600, policy: str = "hold-target",
           restore: bool = False, run_s: int = 900, irc: str = "coordinated",
           extra: list[dict] | None = None) -> Scenario:
    events: list[dict] = [{"atS": TRIP_AT, "action": action, "value": restart}]
    if restore:
        events.append({"atS": TRIP_AT + int(restart or 600), "action": "chiller-restore"})
    return Scenario.model_validate({
        "config": {"trayGroups": 5, "pumps": 3, "policy": irc, "outagePolicy": policy},
        "environment": {"facilityVolumeL": v_m3 * 1000.0, "tank": tank, "ups": list(ups)},
        "durationS": TRIP_AT + run_s,
        "events": events + (extra or []),
    })


def closed_target(v_m3: float, q: float = Q_KW) -> float:
    ts_max = TARGET - A_SI * q
    return rt.time_to_supply(ts_max, q, LOOP_KJ_PER_K, v_m3 * 1000 * WATER_KJ_PER_L_K,
                             T_SET, T_F0, T_SET, C_S, G)


def closed_rated(v_m3: float) -> float:
    return rt.time_to_facility(RATED, Q_KW, LOOP_KJ_PER_K, v_m3 * 1000 * WATER_KJ_PER_L_K,
                               T_SET, T_F0, T_SET, C_S, G)


# --- The published tables ------------------------------------------------------

# DCI-108's volume table (minutes to the silicon target) and its 40 °C table.
VOLUME_TABLE = {0.25: 5.93, 0.5: 9.61, 1.0: 16.81, 2.0: 31.08, 5.0: 73.76}
RATED_TABLE = {0.25: 2.4, 0.5: 4.5, 1.0: 8.6, 2.0: 16.7, 5.0: 40.7}


def test_coolant_alone_lasts_116_seconds():
    assert closed_target(0.0) == pytest.approx(LOOP_KJ_PER_K * (TS_MAX - T_SET) / Q_KW)
    assert round(closed_target(0.0)) == 116
    _, _, summary = simulate(outage(0.0))
    # The engine gets there one tick later than the closed form's 116.3 s:
    # the closed form holds the coolant's heat capacity at its value when
    # the chillers stop (32 °C), and the engine reads it every tick, and it
    # grows by about 0.4 % as the coolant warms to 60 °C (DCI-125).
    assert summary.silicon_target_at_s == 117
    assert summary.ride_through_min == 1.94
    assert summary.rated_min is None and summary.facility_limit_at_s is None


@pytest.mark.parametrize("v_m3", sorted(VOLUME_TABLE))
def test_the_volume_table_comes_out_of_the_closed_form_and_the_engine(v_m3):
    """Acceptance: the five-row volume table, to the second decimal of a
    minute from the closed form and within two ticks from the trace. (One
    tick until the coolant's properties became per-tick, DCI-125: the
    engine's heat capacity grows as the loop warms and the closed form's
    does not, which puts the trace 0.9 to 1.5 s behind it.)"""
    exact = closed_target(v_m3)
    assert round(exact / 60.0, 2) == VOLUME_TABLE[v_m3]
    trace, _, summary = simulate(outage(v_m3, run_s=int(exact) + 60))
    assert 0 <= summary.silicon_target_at_s - exact <= 2.0
    # The read-out at the moment of the outage is the same closed form.
    assert trace[TRIP_AT].ride_through_s == pytest.approx(exact, abs=0.06)
    assert summary.ride_through_min == round(exact / 60.0, 2)


@pytest.mark.parametrize("v_m3", sorted(RATED_TABLE))
def test_the_rated_limit_table_comes_out_of_the_closed_form_and_the_engine(v_m3):
    exact = closed_rated(v_m3)
    assert round(exact / 60.0, 1) == RATED_TABLE[v_m3]
    trace, _, summary = simulate(outage(v_m3, run_s=int(exact) + 60))
    assert 0 <= summary.facility_limit_at_s - exact <= 1.5
    assert trace[TRIP_AT].rated_left_s == pytest.approx(exact, abs=0.06)
    # The equipment's rating runs out before the silicon's.
    assert exact < closed_target(v_m3)


def test_the_corrected_form_is_the_exact_paths_asymptote_and_the_naive_one_runs_short():
    for v_m3 in VOLUME_TABLE:
        cf = v_m3 * 1000 * WATER_KJ_PER_L_K
        exact = closed_target(v_m3)
        quasi = rt.quasi_steady_time_to_target(Q_KW, LOOP_KJ_PER_K, cf, T_SET, T_F0, TS_MAX, C_S, G)
        naive = rt.naive_time_to_target(Q_KW, LOOP_KJ_PER_K, cf, T_SET, T_F0, T_SET, TS_MAX, C_S, G)
        assert abs(quasi - exact) < 0.01            # seconds
        assert 0.4 * 60 <= exact - naive <= 0.8 * 60
        # The residual is the transient the corrected form drops.
        phi = cf / (cf + LOOP_KJ_PER_K)
        lam = G * (1 / LOOP_KJ_PER_K + 1 / cf)
        t_b = exact - cf * (rt.hold_limit(Q_KW, C_S, G, T_SET) - T_F0) / Q_KW
        residual = cf * (Q_KW / G) * (1 - phi) * math.exp(-lam * t_b) / Q_KW
        assert quasi - exact == pytest.approx(residual, abs=1e-6)


def test_the_closed_path_obeys_its_own_differential_equations():
    """state_at against a fine independent integration, from a state with the
    supply above its setpoint and cold facility water (the valve pulls the
    supply down, holds it, then runs out of travel)."""
    cf = 800 * WATER_KJ_PER_L_K
    q, ts, tf, dt = 150.0, 40.0, 20.0, 0.01
    a, b = ts, tf
    for step in range(1, 60001):
        want = q + LOOP_KJ_PER_K * (a - T_SET) / dt
        flow = max(min(want, G * (a + q / C_S - b)), 0.0)
        a += (q - flow) * dt / LOOP_KJ_PER_K
        b += flow * dt / cf
        if step % 5000 == 0:
            ca, cb = rt.state_at(step * dt, q, LOOP_KJ_PER_K, cf, ts, tf, T_SET, C_S, G)
            assert ca == pytest.approx(a, abs=0.02), step * dt
            assert cb == pytest.approx(b, abs=0.02), step * dt


def test_ride_through_never_falls_with_volume_and_never_rises_with_heat():
    volumes = [0, 0.05, 0.1, 0.25, 0.5, 1, 2, 3, 5, 10, 20]
    times = [closed_target(v) for v in volumes]
    assert all(b >= a for a, b in zip(times, times[1:])), times
    rated = [closed_rated(v) for v in volumes[1:]]
    assert all(b >= a for a, b in zip(rated, rated[1:])), rated
    for v in (0, 0.25, 1, 5):
        by_heat = [closed_target(v, q) for q in range(20, 241, 10)]
        assert all(b <= a for a, b in zip(by_heat, by_heat[1:])), (v, by_heat)
    # And in the engine, by utilisation.
    last = None
    for util in (40, 70, 100):
        sc = outage(1.0, run_s=3000)
        sc.workload.util_pct = util
        _, _, summary = simulate(sc)
        assert last is None or summary.ride_through_min <= last
        last = summary.ride_through_min


# --- The heat ledger with no chiller -------------------------------------------

@pytest.mark.parametrize("tank", ["mixed", "stratified"])
def test_with_no_chiller_the_it_heat_is_in_the_coolant_or_the_facility_water(tank):
    """IT heat = d(stored coolant)/dt + d(stored facility)/dt on every tick,
    and summed over the outage."""
    trace, _, _ = simulate(outage(1.0, tank=tank, run_s=1300))
    out = trace[TRIP_AT:]
    assert all(not s.facility_cooling for s in out)
    it_kj = 0.0
    for s, nxt in zip(out, out[1:]):
        # What crossed the plates is in the facility water one tick later...
        assert nxt.facility_stored_kj - s.facility_stored_kj == pytest.approx(
            s.heat_removed_kw, abs=0.02), s.t
        # ...and the rest is in the coolant: 810.4 kJ/K times the supply's
        # move (two readings rounded to 0.01 K).
        assert LOOP_KJ_PER_K * (nxt.sec_supply_c - s.sec_supply_c) == pytest.approx(
            s.storage_kw, abs=LOOP_KJ_PER_K * 0.0101 + 0.01), s.t
        assert s.it_load_kw == pytest.approx(s.heat_removed_kw + s.storage_kw, abs=0.02)
        it_kj += s.it_load_kw
    coolant = LOOP_KJ_PER_K * (out[-1].sec_supply_c - out[0].sec_supply_c)
    water = out[-1].facility_stored_kj - out[0].facility_stored_kj
    assert coolant + water == pytest.approx(it_kj, rel=0.0005)
    assert it_kj > 150_000        # a real run, not a vacuous one
    # The mixed volume's stored heat is its heat capacity times its
    # temperature, with the water's properties written here.
    if tank == "mixed":
        for s in out[::50]:
            assert s.facility_stored_kj == pytest.approx(
                1000 * WATER_KJ_PER_L_K * s.facility_water_c, abs=1000 * WATER_KJ_PER_L_K * 0.0051)


@pytest.mark.parametrize("scenario", [
    outage(1.0, run_s=1300),
    outage(0.5, tank="stratified", run_s=900),
    outage(0.0, run_s=400),
    outage(2.0, ups=("cdu_pumps",), action="utility-loss", run_s=300),
    outage(0.25, restore=True, restart=300, run_s=700),
], ids=["mixed", "stratified", "coolant-alone", "facility-pumps-dark", "restored"])
def test_the_twins_heat_balance_holds_through_an_outage(scenario):
    """The same balance test_engine.py runs, each side rebuilt from the
    trace with literals: rack loop, facility loop, the exchanger's own rate
    equation between the reported inlets, storage, silicon."""
    assert_heat_balance(scenario, 100)


def test_no_heat_leaves_when_nothing_circulates():
    for sc in (outage(0.0), outage(2.0, ups=("cdu_pumps",), action="utility-loss")):
        trace, _, _ = simulate(sc)
        for s in trace[TRIP_AT:]:
            assert s.heat_removed_kw == 0 and s.fac_flow_lpm == 0
            assert s.facility_water_c is None


# --- Stratified tank -------------------------------------------------------------

@pytest.mark.parametrize("v_m3", [0.5, 1.0, 2.0])
def test_a_layered_tank_holds_the_setpoint_for_the_first_pass_then_ends_abruptly(v_m3):
    trace, _, strat = simulate(outage(v_m3, tank="stratified", run_s=2400))
    _, _, mixed = simulate(outage(v_m3, run_s=2400))
    back = trace[TRIP_AT].fac_return_c
    first_pass = v_m3 * 1000 * WATER_KJ_PER_L_K * (back - T_F0) / Q_KW
    arrived = next(s.t for s in trace[TRIP_AT:] if s.facility_water_c > T_F0 + 0.5) - TRIP_AT
    assert abs(arrived - first_pass) <= 2.0
    before = trace[TRIP_AT + arrived - 1]
    after = trace[TRIP_AT + arrived + 1]
    assert before.sec_supply_c == 32.0 and not before.fac_valve_saturated
    assert after.facility_water_c - before.facility_water_c > 15      # a step, not a ramp
    assert after.fac_valve_saturated
    # Same water, used better: longer in the rated range, later at the target.
    assert strat.facility_limit_at_s > mixed.facility_limit_at_s
    assert strat.silicon_target_at_s > mixed.silicon_target_at_s


@pytest.mark.parametrize("v_m3", [0.25, 1.0, 5.0])
def test_a_layered_tanks_read_outs_run_short_never_long(v_m3):
    """After the first pass there is no closed form; the read-outs are
    estimates, and they must err on the safe side."""
    trace, _, summary = simulate(outage(v_m3, tank="stratified", run_s=5200))
    for s in trace[TRIP_AT:]:
        since = s.t - TRIP_AT
        if since < summary.facility_limit_at_s:
            left = summary.facility_limit_at_s - since
            assert s.rated_left_s <= left + 1.0, s.t
            assert left - s.rated_left_s <= 0.16 * summary.facility_limit_at_s, s.t
        if since < summary.silicon_target_at_s:
            left = summary.silicon_target_at_s - since
            assert s.ride_through_s <= left + 1.0, s.t
            assert left - s.ride_through_s <= 0.08 * summary.silicon_target_at_s, s.t


def test_a_mixed_volumes_read_outs_count_down_to_the_trace(v_m3=1.0):
    trace, _, summary = simulate(outage(v_m3, run_s=1100))
    for s in trace[TRIP_AT:TRIP_AT + summary.silicon_target_at_s]:
        since = s.t - TRIP_AT
        assert s.ride_through_s == pytest.approx(summary.silicon_target_at_s - since, abs=1.6), s.t
        assert s.heat_budget_kj == pytest.approx(s.it_load_kw * s.ride_through_s, rel=1e-3, abs=20)
        if since < summary.facility_limit_at_s:
            assert s.rated_left_s == pytest.approx(summary.facility_limit_at_s - since, abs=1.6), s.t
        else:
            assert s.rated_left_s == 0


# --- Pumps on the UPS, or not ----------------------------------------------------

def test_with_the_cdu_pumps_dark_silicon_passes_its_trip_in_about_23_seconds():
    """Spec: 'trip within 20 to 26 s on standard'. 30 kJ/K per bank at 40 kW
    is 1.33 K/s from 56.47 °C: 21.4 s to 85 °C, 22.9 s to 87 °C."""
    assert (TARGET - 56.467) / (40 / 30.0) == pytest.approx(21.4, abs=0.05)
    assert (TRIP - 56.467) / (40 / 30.0) == pytest.approx(22.9, abs=0.05)
    sc = outage(2.0, ups=("facility_pumps",), action="utility-loss", run_s=300)
    trace, log, summary = simulate(sc)
    assert trace[TRIP_AT].pumps_alive == 0 and trace[TRIP_AT].sec_flow_lpm == 0
    assert trace[TRIP_AT].ride_through_s == pytest.approx(21.4, abs=0.1)
    assert summary.silicon_target_at_s == 22
    assert 20 <= summary.silicon_trip_at_s <= 26
    assert summary.silicon_trip_at_s == 23
    assert summary.tripped and summary.trips == 5
    assert summary.rated_min is None
    # 2 m³ of facility water did not move the answer.
    _, _, none = simulate(outage(0.0, ups=("facility_pumps",), action="utility-loss", run_s=300))
    assert none.silicon_trip_at_s == summary.silicon_trip_at_s
    assert any("CDU pumps are not on the UPS" in e.message for e in log)
    # The coolant out in the loop does not warm: the heat is in the plates.
    assert trace[TRIP_AT + 40].sec_supply_c == trace[TRIP_AT].sec_supply_c


def test_with_only_the_facility_pumps_dark_the_coolant_is_the_whole_buffer():
    _, log, summary = simulate(outage(2.0, ups=("cdu_pumps",), action="utility-loss", run_s=300))
    assert summary.silicon_target_at_s == 117
    assert any("Facility pumps are not on the UPS" in e.message for e in log)
    assert any("the facility pumps are stopped" in e.message for e in log)
    # With both on the UPS the same 2 m³ buys half an hour.
    _, _, both = simulate(outage(2.0, action="utility-loss", run_s=300))
    assert both.ride_through_min == 31.08


def test_a_chiller_trip_alone_stops_no_pump():
    trace, _, _ = simulate(outage(1.0, ups=(), run_s=200))
    assert all(s.pumps_alive == 3 and s.facility_pumps_on for s in trace)


# --- Spending the budget -----------------------------------------------------------

# DCI-108's policy table, flat-cap columns: heat kW, dynamic share, clock, work.
POLICY_TABLE = {300: (108.1, 0.500, 0.794, 238), 600: (61.7, 0.248, 0.629, 377),
                900: (43.2, 0.148, 0.529, 476)}


@pytest.mark.parametrize("restart", sorted(POLICY_TABLE))
def test_the_policy_table_comes_out_of_the_engine(restart):
    heat, share, clock, work = POLICY_TABLE[restart]
    # The closed form: P·T = C·(T* − a·P − T_set).
    p_c = (TARGET - T_SET) * LOOP_KJ_PER_K / (restart + A_SI * LOOP_KJ_PER_K)
    assert round(p_c, 1) == heat
    trace, log, flat = simulate(outage(0.0, restart=restart, policy="flat-cap",
                                       restore=True, run_s=restart + 200))
    during = trace[TRIP_AT:TRIP_AT + restart]
    assert {s.it_load_kw for s in during} == {round(p_c, 2)}
    assert round((during[0].it_load_kw - 16) / 184, 3) == share
    assert round(((during[0].it_load_kw - 16) / 184) ** (1 / 3), 3) == clock
    assert round(flat.work_full_s) == work
    # It survives: no trip, settled silicon reaches the target only as the
    # chillers return, and the lagged reading never gets there.
    assert not flat.tripped and flat.trips == 0 and flat.silicon_trip_at_s is None
    assert flat.silicon_target_at_s is None
    # The last outage tick is one tick's warming (P/C) short of the target,
    # less what the coolant's growing heat capacity holds back: the cap is
    # sized on the heat capacity at the outage, and the engine reads it per
    # tick, so the flat cap leaves about 0.1 K unspent (0.02 K before
    # DCI-125).
    gap = TARGET - p_c / LOOP_KJ_PER_K - during[-1].chip_steady_c
    assert 0.0 <= gap <= 0.15
    assert max(s.chip_temp_c for s in during) < TARGET
    assert any("IRC flat cap set to" in e.message for e in log)


@pytest.mark.parametrize("restart", sorted(POLICY_TABLE))
def test_a_flat_cap_survives_and_does_more_work_than_holding_the_target(restart):
    """Spec: on V_f = 0, T_r = 600 s, flat-cap survives and does more work
    than hold-target, which trips. With this engine's controller that holds
    at 300 s and 900 s too (the spec expected hold-target to survive 300 s)."""
    _, _, flat = simulate(outage(0.0, restart=restart, policy="flat-cap",
                                 restore=True, run_s=restart + 60))
    _, _, hold = simulate(outage(0.0, restart=restart, policy="hold-target",
                                 restore=True, run_s=restart + 60))
    assert not flat.tripped
    assert hold.tripped and hold.trips == 4 and hold.silicon_trip_at_s == 141
    assert flat.work_full_s > hold.work_full_s + 50


def test_the_engines_hold_target_numbers_the_document_quotes():
    works = {}
    for restart in (300, 600, 900):
        _, log, hold = simulate(outage(0.0, restart=restart, restore=True, run_s=restart + 60))
        works[restart] = round(hold.work_full_s)
        trips = [e.t - TRIP_AT for e in log if "powered off" in e.message]
        assert trips == [149, 154, 159, 164]
    assert works == {300: 180, 600: 221, 900: 250}


def test_the_flat_cap_is_not_the_optimum_and_is_close_to_the_bound():
    """spec_ride_through.md section 8: a glide at the end beats the flat cap
    (the spec's optimality claim is false), and Theorem 3 bounds every policy."""
    horizon, dt = 600.0, 0.05
    budget = TARGET - T_SET

    def run(power_at):
        ts, t, work, peak = T_SET, 0.0, 0.0, 0.0
        while t < horizon - 1e-9:
            p = power_at(ts)
            peak = max(peak, ts + A_SI * p)
            work += rt.clock_fraction(p, 16.0, 200.0) * dt
            ts += p * dt / LOOP_KJ_PER_K
            t += dt
        return work, peak

    p_c = budget * LOOP_KJ_PER_K / (horizon + A_SI * LOOP_KJ_PER_K)
    flat, flat_peak = run(lambda ts: p_c)
    glide, glide_peak = run(lambda ts: max(min(69.7, (TARGET - ts) / A_SI), 30.0))
    assert flat_peak <= TARGET + 1e-6 and glide_peak <= TARGET + 1e-6     # both feasible
    assert round(flat) == 377 and glide > flat + 10
    bound = horizon * rt.clock_fraction(LOOP_KJ_PER_K * (budget - A_SI * 30.0) / horizon, 16.0, 200.0)
    assert flat < glide < bound
    assert flat / bound > 0.96
    # Theorem 2's hypothesis is what the glide breaks: it ends below its mean.
    # Theorem 1: at equal stored heat a constant beats a two-level schedule.
    two_level = 0.5 * (rt.clock_fraction(p_c + 20, 16, 200) + rt.clock_fraction(p_c - 20, 16, 200))
    assert two_level < rt.clock_fraction(p_c, 16, 200)


def test_the_flat_cap_solver_is_a_bisection_on_a_falling_function():
    def time_at(p):
        return rt.time_to_supply(TARGET - A_SI * p, p, LOOP_KJ_PER_K, 1000 * WATER_KJ_PER_L_K,
                                 T_SET, T_F0, T_SET, C_S, G)
    times = [time_at(p) for p in range(30, 201, 5)]
    assert all(b < a for a, b in zip(times, times[1:]))
    p, ok = rt.flat_cap_heat(1800.0, 30.0, 200.0, time_at)
    assert ok and time_at(p) == pytest.approx(1800.0, abs=1e-3)
    assert rt.flat_cap_heat(60.0, 30.0, 200.0, time_at) == (200.0, True)
    p, ok = rt.flat_cap_heat(1e6, 30.0, 200.0, time_at)
    assert (p, ok) == (30.0, False)


def test_a_flat_cap_with_facility_water_uses_the_water_too():
    restart = 1500
    trace, _, summary = simulate(outage(1.0, restart=restart, policy="flat-cap",
                                        restore=True, run_s=restart + 30))
    during = trace[TRIP_AT:TRIP_AT + restart]
    heats = {s.it_load_kw for s in during}
    assert len(heats) == 1 and 61.4 < heats.pop() < 200
    assert not summary.tripped and summary.silicon_target_at_s is None
    assert during[-1].chip_steady_c == pytest.approx(TARGET, abs=0.15)


def test_when_even_the_floor_runs_out_the_log_says_when():
    # 30 kW lasts C·(85 − 32 − a·30)/30 = 1,340 s on the coolant alone.
    floor_s = LOOP_KJ_PER_K * (TARGET - T_SET - A_SI * 30.0) / 30.0
    assert round(floor_s) == 1340
    trace, log, _ = simulate(outage(0.0, restart=1500, policy="flat-cap", run_s=1400))
    assert trace[TRIP_AT + 5].cap_pct == 15.0
    said = [e.message for e in log if "flat cap is at its floor" in e.message]
    assert said and "1340 s" in said[0] and "1500 s" in said[0]
    # A 15-minute restart is inside it (the spec said it was not).
    _, _, summary = simulate(outage(0.0, restart=900, policy="flat-cap", restore=True, run_s=960))
    assert not summary.tripped


def test_a_new_restart_estimate_resizes_the_flat_cap():
    later = [{"atS": TRIP_AT + 200, "action": "chiller-trip", "value": 700}]
    trace, log, summary = simulate(outage(0.0, restart=600, policy="flat-cap", run_s=900, extra=later))
    first, second = trace[TRIP_AT + 100].it_load_kw, trace[TRIP_AT + 300].it_load_kw
    assert first == 61.72 and second < first
    assert sum("IRC flat cap set to" in e.message for e in log) == 2
    # The new cap spends what is left by the new time: 200 s + 700 s.
    end = trace[TRIP_AT + 899]
    assert end.chip_steady_c == pytest.approx(TARGET, abs=0.12)
    assert not summary.tripped


def test_the_chillers_coming_back_ends_the_outage():
    trace, log, _ = simulate(outage(1.0, restart=300, restore=True, run_s=900))
    back = trace[TRIP_AT + 300]
    assert back.facility_cooling and back.fac_supply_c == 17.0
    assert back.facility_water_c is None and back.ride_through_s is None
    assert trace[-1].sec_supply_c == 32.0
    assert any("Chillers back after 300 s" in e.message for e in log)


def test_flat_cap_without_the_coordinated_policy_is_flagged_and_does_nothing():
    sc = outage(0.0, policy="flat-cap", irc="uncoordinated", run_s=300)
    trace, _, _ = simulate(sc)
    assert all(s.cap_pct == 100 for s in trace)
    assert {v.rule_id: v.level for v in validate(sc)}["outage-policy"] == "warning"
    assert "outage-policy" not in {v.rule_id for v in validate(outage(0.0, policy="flat-cap"))}


# --- What the log says --------------------------------------------------------------

def test_the_log_states_both_countdowns_and_names_the_limit_that_ends_first():
    """Acceptance: the guided scenario's log states both countdowns and names
    which limit ends the ride-through."""
    from app.presets import GUIDED_SCENARIOS

    guided = {g.id: g for g in GUIDED_SCENARIOS}
    _, log, summary = simulate(guided["chillers-stop"].scenario)
    line = next(e.message for e in log if e.message.startswith("Ride-through on"))
    assert "rated 40 °C inlet in 8.6 min" in line
    assert "85 °C target in 16.8 min" in line
    assert "The rated limit ends the ride-through first" in line
    assert summary.rated_min == 8.61 and summary.ride_through_min == 16.81
    # The other cases name the silicon limit.
    _, log, _ = simulate(guided["chillers-stop-pumps-dark"].scenario)
    assert any("the silicon limit ends this ride-through" in e.message for e in log)
    _, log, _ = simulate(outage(0.0))
    assert any("The silicon limit ends this ride-through" in e.message for e in log)


def test_guided_ride_through_copy_is_read_off_the_traces():
    """Every number the three guided scenarios quote."""
    from app.presets import GUIDED_SCENARIOS

    guided = {g.id: g for g in GUIDED_SCENARIOS}

    sc = guided["chillers-stop"].scenario
    assert sc.environment.facility_volume_l == 1000 and sc.events[0].at_s == TRIP_AT
    trace, _, summary = simulate(sc)
    opened = next(s for s in trace if s.t > TRIP_AT and s.fac_valve_saturated)
    assert opened.t - TRIP_AT == 257 and round(opened.facility_water_c, 1) == 29.3
    assert summary.facility_limit_at_s == 517 and summary.silicon_target_at_s == 1010
    assert round(trace[TRIP_AT + 517].sec_supply_c, 1) == 40.9
    assert 59 < trace[TRIP_AT + 1010].facility_water_c < 61
    assert round(summary.rated_min, 1) == 8.6 and round(summary.ride_through_min, 1) == 16.8
    assert round(summary.ride_through_min - summary.rated_min, 1) == 8.2
    assert not summary.tripped and summary.capped_seconds > 0
    _, _, two = simulate(outage(2.0, run_s=1900))
    assert (two.facility_limit_at_s, two.silicon_target_at_s) == (1001, 1866)
    assert (two.rated_min, two.ride_through_min) == (16.67, 31.08)

    sc = guided["chillers-stop-pumps-dark"].scenario
    assert sc.environment.ups == ["facility_pumps"] and sc.environment.facility_volume_l == 2000
    trace, log, summary = simulate(sc)
    assert round(trace[TRIP_AT].ride_through_s) == 21 and summary.silicon_trip_at_s == 23
    assert min(e.t for e in log if "powered off" in e.message) - TRIP_AT == 31
    assert {s.sec_supply_c for s in trace[TRIP_AT:TRIP_AT + 60]} == {32.0}
    more = sc.model_copy(deep=True)
    more.environment.facility_volume_l = 5000
    assert simulate(more)[2].silicon_trip_at_s == 23

    sc = guided["chillers-stop-flat-cap"].scenario
    trace, _, flat = simulate(sc)
    assert trace[TRIP_AT + 1].it_load_kw == 61.72 and trace[TRIP_AT + 1].cap_pct == 30.9
    assert round(TS_MAX - T_SET, 1) == 28.6
    assert round(flat.work_full_s) == 377 and not flat.tripped
    hold_sc = sc.model_copy(deep=True)
    hold_sc.config.outage_policy = "hold-target"
    _, _, hold = simulate(hold_sc)
    assert round(hold.work_full_s) == 221 and hold.trips == 4
    bound = 600 * rt.clock_fraction(LOOP_KJ_PER_K * (TARGET - T_SET - A_SI * 30.0) / 600, 16.0, 200.0)
    assert round(bound) == 391 and 0.96 < flat.work_full_s / bound < 0.97


# --- Nothing changes without an outage ----------------------------------------------

BASELINE = json.loads((Path(__file__).parent / "ridethrough_baseline.json").read_text())


@pytest.mark.parametrize("run", BASELINE["runs"], ids=lambda r: r["name"])
def test_no_trace_from_before_ride_through_changed(run):
    """Acceptance: no existing trace changes without a chiller-trip or
    utility-loss event. ``ridethrough_baseline.json`` holds 26 scenarios and
    the digest of each one's trace, log and summary as the engine produced
    them before DCI-108 touched it, over the fields that existed then. If a
    later item changes one of these on purpose, re-derive its digest and say
    so; the ride-through fields themselves are covered by the golden store."""
    trace, log, summary = simulate(Scenario.model_validate(run["scenario"]))
    assert len(trace) == run["ticks"]
    old = {
        "trace": [{k: v for k, v in s.model_dump(by_alias=True).items()
                   if k in BASELINE["traceFields"]} for s in trace],
        "log": [e.model_dump() for e in log],
        "summary": {k: v for k, v in summary.model_dump(by_alias=True).items()
                    if k in BASELINE["summaryFields"]},
    }
    blob = json.dumps(old, sort_keys=True, ensure_ascii=False)
    assert hashlib.sha256(blob.encode()).hexdigest() == run["sha256"]
    # And the new fields are inert.
    for s in trace:
        assert s.facility_cooling and s.facility_pumps_on
        assert (s.facility_water_c, s.facility_stored_kj, s.ride_through_s,
                s.rated_left_s, s.heat_budget_kj, s.work_full_s) == (None,) * 6
    assert (summary.ride_through_min, summary.rated_min, summary.work_full_s,
            summary.silicon_target_at_s, summary.tripped) == (None, None, None, None, False)


# --- The document and its script ---------------------------------------------------

def _tables_script():
    path = REPO / "tools" / "cdu_ridethrough_tables.py"
    spec = importlib.util.spec_from_file_location("cdu_ridethrough_tables", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_documents_tables_are_what_the_script_computes():
    """The tables in spec_ride_through.md are regenerated, not copied."""
    script = _tables_script()
    stale = script.check(script.DOC.read_text(), script.compute())
    assert not stale, (
        f"spec_ride_through.md tables out of date: {stale}. Run "
        "PhysicsCDU/backend/.venv/bin/python tools/cdu_ridethrough_tables.py --write")


def test_the_scripts_own_simulation_agrees_with_the_closed_forms():
    """The 50 ms simulation in the script shares no code with ridethrough.py."""
    script = _tables_script()
    for v_m3 in (0.0, 0.25, 1.0, 5.0):
        sim, _, _ = script.euler(v_m3, "silicon")
        assert sim == pytest.approx(closed_target(v_m3), abs=0.6)      # 0.01 min
    for v_m3 in (0.25, 1.0, 5.0):
        sim, _, _ = script.euler(v_m3, "rated")
        assert sim == pytest.approx(closed_rated(v_m3), abs=0.6)


def test_ridethrough_module_is_pure():
    assert_engine_is_pure(rt)


def test_a_vanishing_facility_volume_is_no_stored_water():
    """Hypothesis found this: 2e-313 L divided to an infinite temperature."""
    trace, _, _ = simulate(Scenario.model_validate({
        "environment": {"facilityVolumeL": 2.2250738585e-313}, "durationS": 10,
        "events": [{"atS": 0, "action": "chiller-trip", "value": 30}]}))
    assert all(s.fac_supply_c < 100 and s.facility_water_c is None for s in trace)
