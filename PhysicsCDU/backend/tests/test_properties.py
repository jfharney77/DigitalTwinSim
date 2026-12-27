"""Property-based tests (future_enhancements/38): the heat balance in
``test_engine.py`` holds on a few authored scenarios; here Hypothesis writes
the scenarios and the same balance is asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). Every configuration field is bounded in the model, so
there is no ``DOMAIN`` to state; an event's ``value`` has no bounds at all, so
``ACTIONS`` gives each action the range of the field it sets.
``test_anything_the_model_accepts_runs`` drops that and draws whatever the
model lets through.

Each side of the balance is rebuilt from the trace's own fields with the
physical constants written out here as literals, the way ``test_engine.py``
does it: a test that divides the engine's algebra back out with the engine's
own constants cannot fail.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

from app.engine import simulate
from app.main import app
from app.models import CduConfig, Environment, Scenario, SimEvent, Workload
from tests.test_engine import coolant_kj_per_l_k
from twinkit.proptest import (
    assert_close,
    assert_http_rejects,
    assert_monotone,
    assert_no_negatives,
    assert_rejected,
    assert_replays_identically,
    assert_tick_clock,
    describe,
    invalid_payloads,
    like,
    property_settings,
    regression_params,
    scenarios,
)

# The loop's time constant is about 47 s with the facility valve wide open
# (longer on a starved branch) and the silicon's 15 s; a trip cascade
# staggers over about 40 s. 400 s shows a step settle, caps engage and banks
# trip, and 200 scenarios run twice in seconds.
MAX_TICKS = 400

DOMAIN: dict = {}  # every configuration field carries its bounds in the model

PUMP = st.integers(0, 2)  # the model allows 2 or 3 pumps; index 2 may not exist

# What each event sets, and so what range its payload has.
ACTIONS = {
    "set-util": {"value": like(Workload, "util_pct").map(float)},
    "set-facility-supply": {"value": like(Environment, "facility_supply_c")},
    "set-dew-point": {"value": like(Environment, "dew_point_c")},
    "set-min-supply": {"value": like(CduConfig, "min_supply_c")},
    "set-facility-flow-cap": {"value": like(Environment, "facility_flow_pct")},
    "set-fouling": {"value": like(Environment, "hx_fouling_pct")},
    "fail-pump": {"index": PUMP},
    "restore-pump": {"index": PUMP},
    "add-tray-group": {},
    "remove-tray-group": {},
    # Ride-through (DCI-108): the value is the restart estimate in seconds.
    "chiller-trip": {"value": st.floats(30, 1800)},
    "utility-loss": {"value": st.floats(30, 1800)},
    "chiller-restore": {},
    # The manifold (DCI-068): a branch's resistance multiplier.
    "set-branch-fouling": {"index": st.integers(0, 5), "value": st.floats(1, 25)},
    # The strainer (TI-045): its resistance over clean.
    "set-strainer": {"value": st.floats(1, 20)},
    # Loop pressure (DCI-318): the tank's charge, and the strainer by its
    # other names (load with no value is four times clean).
    "lose-tank-charge": {},
    "restore-tank-charge": {},
    "load-strainer": {"value": st.one_of(st.none(), st.floats(1, 20))},
    "clean-strainer": {},
}

SCENARIOS = scenarios(
    Scenario, duration="duration_s", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_s", actions=ACTIONS, overrides=DOMAIN,
)
ANYTHING = scenarios(
    Scenario, duration="duration_s", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_s", wild=True,
)
INVALID = invalid_payloads(Scenario, SCENARIOS)

# Physical constants, as literals (see the module docstring).
BANK_KW = 40.0
BANK_IDLE = 0.08
# The rack coolant's ρ·cp is Dow's 30 % propylene glycol table read at each
# tick's supply temperature, as the engine reads it; the rows are written out
# in tests/test_engine.py (DCI-125).
RHO_WATER = 0.998
CP_WATER = 4.186
HX_RATED_KW = 220.0
PUMP_SINGLE_LPM = 210.0
PUMP_PARALLEL_EXP = 0.65
PUMP_MAX_KW = 3.0
DEW_MARGIN = 2.0
CAP_FLOOR_PCT = 15.0
RUNAWAY_C = 95.0
MAX_BANKS = 6


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config

    assert_tick_clock(trace, clock="t", duration=scenario.duration_s)
    # approach_c is signed: the coolant follows a facility-water step with the
    # loop's lag, so for a while after an upward step the rack coolant
    # reads below the new facility temperature. Everything else is an amount
    # or a Celsius reading that cannot go below the 8 °C / 2 °C model minima.
    # storage_kw is negative while the inventory gives heat back.
    assert_no_negatives(trace, clock="t", signed=("approach_c", "storage_kw", "hot_end_gap_c"))
    # Delivered energy only accumulates. (trips is not monotone: installing a
    # bank into a slot clears that slot's tripped flag.)
    assert_monotone(trace, ["delivered_kwh"], clock="t")

    # Replay the two dials the balance needs and the trace does not carry.
    events = sorted(scenario.events, key=lambda e: e.at_s)
    ei = 0
    util = scenario.workload.util_pct / 100.0
    facility_raised = False
    strainer_on = (scenario.strainer is not None
                   or any(e.action in ("set-strainer", "load-strainer",
                                       "clean-strainer") for e in events))
    clog = scenario.strainer.multiplier if scenario.strainer is not None else 1.0
    outage_seen = False
    outage = False
    prev = None
    cap_in_force = 100.0  # the cap a tick's heat was computed with is the previous tick's
    prev_kwh = 0.0
    joules_kwh = 0.0
    for s in trace:
        fired = False
        while ei < len(events) and events[ei].at_s <= s.t:
            ev = events[ei]
            ei += 1
            fired = True
            if ev.action == "set-util" and ev.value is not None:
                util = max(0.0, min(1.0, ev.value / 100.0))
            elif ev.action == "set-facility-supply":
                facility_raised = True
            elif ev.action in ("chiller-trip", "utility-loss"):
                # With the chillers stopped the facility water warms, so it
                # can lead the coolant the way a raised supply does.
                facility_raised = outage_seen = outage = True
            elif ev.action == "chiller-restore":
                outage = False
            elif ev.action == "set-strainer" and ev.value is not None:
                clog = max(1.0, min(20.0, ev.value))
            elif ev.action == "load-strainer":
                clog = max(1.0, min(20.0, 4.0 if ev.value is None else ev.value))
            elif ev.action == "clean-strainer":
                clog = 1.0

        # A flat cap is sized at the start of a tick, like any event, and
        # that tick's heat is already made under it: at the outage, and
        # again on any event during it. It needs banks online and coolant
        # moving. The state reports the cap it then holds.
        if (outage and fired and cfg.policy == "coordinated"
                and cfg.outage_policy == "flat-cap"
                and s.groups_online and s.sec_flow_lpm > 0):
            cap_in_force = s.cap_pct

        # --- Ride-through: inert without an outage, a closed ledger in one ---
        assert s.facility_cooling == (not outage), f"t={s.t}: facility_cooling"
        if not outage:
            assert (s.facility_water_c is None and s.ride_through_s is None
                    and s.rated_left_s is None and s.heat_budget_kj is None
                    and s.work_full_s is None and s.facility_stored_kj is None), (
                f"t={s.t}: a ride-through read-out with the chillers running")
        else:
            if s.facility_water_c is None:
                assert s.heat_removed_kw == 0, (
                    f"t={s.t}: heat left with no chiller and no water circulating")
            if s.ride_through_s is not None:
                assert s.ride_through_s >= 0
            if (prev is not None and prev.facility_stored_kj is not None
                    and s.facility_stored_kj is not None):
                # No chiller: what crossed the plates is in the facility water.
                assert_close(s.facility_stored_kj - prev.facility_stored_kj,
                             prev.heat_removed_kw, 0.016,
                             "facility water's stored heat vs exchanger heat", at=s.t)
        prev = s

        # --- THE identity: load == rack-loop heat == facility-loop heat -----
        q_load = s.groups_online * BANK_KW * (BANK_IDLE + (1 - BANK_IDLE) * util) * cap_in_force / 100.0
        # cap_pct is rounded to 0.1%.
        load_tol = 0.006 + s.groups_online * BANK_KW * 0.00051
        assert_close(s.it_load_kw, q_load, load_tol, "IT load vs banks × utilization × cap", at=s.t)
        # The ledger: IT heat = heat across the exchanger + heat stored in
        # the coolant inventory, each rounded to 0.01 kW.
        assert_close(s.it_load_kw, s.heat_removed_kw + s.storage_kw, 0.016,
                     "IT load vs exchanger heat + storage", at=s.t)

        rho_cp = coolant_kj_per_l_k(s.sec_supply_c)          # kJ/(L·K)
        mcp_sec = s.sec_flow_lpm / 60.0 * rho_cp  # kW/K
        rise = s.sec_return_c - s.sec_supply_c
        if s.sec_flow_lpm > 0:
            # Two temperatures rounded to 0.01 K, flow to 0.1 L/min.
            sec_tol = 0.006 + mcp_sec * 0.0101 + abs(rise) * 0.05 / 60.0 * rho_cp
            assert_close(mcp_sec * rise, s.it_load_kw, sec_tol, "rack-loop m·cp·ΔT vs IT load", at=s.t)
        else:
            assert rise == 0, f"t={s.t}: a return rise with no flow"
            assert s.heat_removed_kw == 0, f"t={s.t}: heat crossed with no coolant moving"

        # The facility water carries exactly what crosses the plates.
        mcp_fac = s.fac_flow_lpm / 60.0 * RHO_WATER * CP_WATER
        fac_rise = s.fac_return_c - s.fac_supply_c
        fac_tol = 0.006 + mcp_fac * 0.0101 + abs(fac_rise) * 0.05 / 60.0 * RHO_WATER * CP_WATER
        assert_close(mcp_fac * fac_rise, s.heat_removed_kw, fac_tol,
                     "facility-loop m·cp·ΔT vs exchanger heat", at=s.t)
        assert fac_rise >= -0.011, f"t={s.t}: facility water left colder than it came"
        if s.fac_flow_lpm > 0:
            # Counterflow cannot cross: facility water that passes the plates
            # never leaves warmer than the coolant arriving at them.
            assert s.fac_return_c <= s.sec_return_c + 0.011, f"t={s.t}: temperature cross"
        else:
            # A closed valve: no facility water passes the plates, so none
            # leaves, and the cross bound has nothing to bound. This happens
            # when facility water arrives warmer than the coolant return
            # (opening would heat the loop, so the controller shuts the valve,
            # see regressions/warm-facility-step-closes-valve.json). The return
            # pipe then reads the stagnant branch at facility supply, and no
            # heat crosses.
            assert s.fac_return_c == s.fac_supply_c, f"t={s.t}: a return rise with the valve shut"
            assert s.heat_removed_kw == 0, f"t={s.t}: heat crossed with no facility water moving"
            assert s.hx_effectiveness == 0, f"t={s.t}: effectiveness with no facility flow"
        assert 0 <= s.hx_effectiveness <= 1, f"t={s.t}: effectiveness {s.hx_effectiveness}"
        assert s.fac_valve_pct <= s.fac_flow_cap_pct + 0.051, f"t={s.t}: valve past the branch limit"

        assert_close(s.hx_load_pct, 100.0 * s.it_load_kw / HX_RATED_KW, 0.053, "exchanger load %", at=s.t)

        # --- Energy ledger: each tick adds this tick's heat ------------------
        assert_close(
            s.delivered_kwh - prev_kwh, s.it_load_kw / 3600.0, 0.00101 + 0.005 / 3600.0,
            "delivered kWh step vs IT load", at=s.t,
        )
        prev_kwh = s.delivered_kwh
        joules_kwh += mcp_sec * rise / 3600.0 if s.sec_flow_lpm > 0 else s.it_load_kw / 3600.0

        # --- Hydraulics --------------------------------------------------------
        assert 0 <= s.pumps_alive <= cfg.pumps, f"t={s.t}: {s.pumps_alive} pumps"
        q_max = PUMP_SINGLE_LPM * s.pumps_alive ** PUMP_PARALLEL_EXP if s.pumps_alive else 0.0
        if strainer_on and s.pumps_alive:
            # A clog lowers what the pumps can push (TI-045): 10 kPa of
            # strainer in 60 kPa of CDU plus the banks' 50 kPa at 60 L/min
            # each, against a pump droop of 3.8 system resistances.
            rack = (50.0 * (340.0 / s.groups_present / 60.0) ** 2
                    if s.groups_present else 0.0)
            droop = 3.80 / s.pumps_alive ** 2
            extra = (clog - 1.0) * 10.0 / (60.0 + rack)
            q_max *= ((1.0 + droop) / (1.0 + extra + droop)) ** 0.5
            assert_close(s.strainer_dp_kpa, clog * 10.0 * (s.sec_flow_lpm / 340.0) ** 2,
                         0.05, "strainer drop", at=s.t)
        else:
            assert strainer_on or s.strainer_dp_kpa is None, f"t={s.t}: a gauge with no strainer model"
        man = scenario.manifold
        if man is not None and man.enabled and man.closure == "curve" and s.groups_present:
            # Pumps on their curves (DCI-068): the setpoint, or less.
            assert s.sec_flow_lpm <= cfg.flow_setpoint_lpm + 0.051, f"t={s.t}: flow past the setpoint"
            assert (s.sec_flow_lpm > 0) == (s.pumps_alive > 0), f"t={s.t}: flow with no pumps"
        elif s.npsh_limited_lpm is not None:
            # Cavitating pumps (DCI-318) hold less than they were asked for:
            # the flow at which what they need equals what the loop gives.
            assert s.cavitating, f"t={s.t}: a flow limit with no cavitation"
            assert_close(s.sec_flow_lpm, s.npsh_limited_lpm, 0.051, "break-off flow", at=s.t)
            assert s.sec_flow_lpm <= min(cfg.flow_setpoint_lpm, q_max) + 0.051, (
                f"t={s.t}: cavitation raised the flow")
        else:
            assert_close(s.sec_flow_lpm, min(cfg.flow_setpoint_lpm, q_max), 0.051, "delivered flow", at=s.t)
        if scenario.loop_pressure is None:
            assert s.npsha_m is None and s.cavitating is None, f"t={s.t}: a suction read-out nobody asked for"
        else:
            assert s.room_kpa_abs is not None and s.vapour_kpa > 0, f"t={s.t}: no suction read-out"
            assert s.high_point_below_room == (s.high_point_kpa_abs < s.room_kpa_abs - 0.0005) or abs(
                s.high_point_kpa_abs - s.room_kpa_abs) < 0.06, f"t={s.t}: high point flag"
            if s.npsh_ratio is not None and s.pumps_alive:
                assert s.cavitating == (s.npsha_m < s.npshr_m) or abs(s.npsha_m - s.npshr_m) < 0.006, (
                    f"t={s.t}: cavitating {s.cavitating} at {s.npsha_m} m against {s.npshr_m} m")
                assert s.npshr_quadratic_m is None or s.npshr_m > 0
        if s.bank_flow_lpm is not None and s.sec_flow_lpm > 0 and s.groups_present:
            # The manifold conserves flow, and the mixed return conserves heat.
            flows = s.bank_flow_lpm
            assert_close(sum(flows), s.sec_flow_lpm, 0.051, "bank flows sum to the loop flow", at=s.t)
            mix = sum(f * t for f, t in zip(flows, s.bank_outlet_c)) / sum(flows)
            assert_close(mix, s.sec_return_c, 0.03, "mixed bank outlets vs return", at=s.t)
        assert 0 <= s.pump_speed_pct <= 100, f"t={s.t}: pump speed {s.pump_speed_pct}%"
        speed = s.pump_speed_pct / 100.0
        assert_close(
            s.pump_power_kw, s.pumps_alive * PUMP_MAX_KW * speed ** 3,
            0.0051 + s.pumps_alive * PUMP_MAX_KW * 3 * 0.00051,
            "pump power vs speed cubed", at=s.t,
        )

        # --- Temperatures ------------------------------------------------------
        # The mixing valve's condensation floor holds on every tick.
        assert s.dew_margin_c >= DEW_MARGIN - 0.011, f"t={s.t}: supply {s.dew_margin_c} K above dew point"
        assert s.sec_return_c >= s.sec_supply_c, f"t={s.t}: return colder than supply"
        assert s.sec_supply_steady_c <= RUNAWAY_C, f"t={s.t}: steady supply past the runaway clamp"
        # The approach is the exchanger's cold-end gap: coolant leaving the
        # plates minus facility water arriving.
        assert_close(s.approach_c, s.hx_out_c - s.fac_supply_c, 0.011, "approach", at=s.t)
        if not facility_raised:
            # No heat exchanger delivers coolant colder than its source.
            assert s.approach_c >= -0.01, f"t={s.t}: supply below facility water"
        if not scenario.events and s.groups_online and s.it_load_kw > 0:
            # With nothing moving the loop from outside, a loaded cold plate
            # is never colder than the liquid feeding it.
            assert s.chip_temp_c >= s.sec_supply_c - 0.011, (
                f"t={s.t}: silicon {s.chip_temp_c} below coolant {s.sec_supply_c}"
            )

        # --- Banks and the controller ---------------------------------------
        assert 0 <= s.groups_online <= s.groups_present <= MAX_BANKS, f"t={s.t}: bank counts"
        assert len(s.bank_status) == MAX_BANKS
        assert s.groups_present == sum(1 for b in s.bank_status if b != "absent")
        # groups_online is the count this tick's heat was computed with;
        # bank_status is read after the trip logic, so on the tick a bank
        # trips the status already shows it gone.
        assert s.bank_status.count("online") <= s.groups_online, f"t={s.t}: more banks online than carried heat"
        assert s.groups_online - s.bank_status.count("online") <= s.bank_status.count("tripped")
        assert s.bank_status.count("tripped") <= s.trips <= MAX_BANKS
        assert CAP_FLOOR_PCT <= s.cap_pct <= 100, f"t={s.t}: cap {s.cap_pct}%"
        if cfg.policy == "uncoordinated":
            assert s.cap_pct == 100 and not s.capping, f"t={s.t}: a cap with no IRC coordination"
        elif not outage_seen:
            # A bank's own trip is armed under the coordinated policy only
            # once an outage has happened (engine.py says why).
            assert s.trips == 0, f"t={s.t}: a firmware trip under the coordinated policy"
        assert (s.cap_pct <= 99.9) if s.capping else (s.cap_pct >= 99.9), f"t={s.t}: capping flag vs cap"
        cap_in_force = s.cap_pct

    # The run's energy, integrated from the rack loop's own flow and rise.
    # The per-tick temperature rounding could all lean one way, so it is
    # allowed on every tick (0.0101 K on at most 400 L/min of PG25).
    assert_close(
        summary.delivered_kwh, joules_kwh, 0.27 * len(trace) / 3600.0 + 0.001,
        "delivered kWh vs integrated rack-loop heat",
    )

    # The summary is the trace, summarised.
    last = trace[-1]
    assert_close(summary.peak_it_kw, max(s.it_load_kw for s in trace), 0.056, "peak IT kW")
    assert summary.steady_it_kw == last.it_load_kw
    assert summary.peak_chip_c == max(s.chip_temp_c for s in trace)
    assert summary.min_cap_pct == min(s.cap_pct for s in trace)
    assert summary.capped_seconds == sum(1 for s in trace if s.capping)
    assert summary.trips == last.trips
    assert summary.delivered_kwh == last.delivered_kwh
    assert all(0 <= e.t <= scenario.duration_s for e in log)


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


@property_settings()
@given(INVALID)
def test_an_invalid_scenario_is_a_validation_error(case):
    payload, label = case
    assert_rejected(Scenario, payload, label)


CLIENT = TestClient(app)


@property_settings(25)
@given(INVALID)
def test_the_http_edge_answers_an_invalid_scenario_with_422(case):
    payload, label = case
    assert_http_rejects(CLIENT, "/api/simulate", payload, label)


@property_settings()
@given(ANYTHING)
def test_anything_the_model_accepts_runs(scenario):
    """Whatever passes validation must not crash the engine: the HTTP edge
    hands the engine every scenario the model accepts."""
    describe(scenario)
    simulate(scenario)


@pytest.mark.parametrize("payload", regression_params(__file__, "every-tick"))
def test_saved_every_tick_regressions(payload):
    check_every_tick(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
