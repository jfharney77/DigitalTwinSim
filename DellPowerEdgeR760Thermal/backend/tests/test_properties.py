"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). The model leaves four configuration fields without
bounds and checks them as validation rules instead, so their domains are
stated in ``DOMAIN`` below; and an event's ``value`` has no bounds at all, so
``ACTIONS`` gives each action the range of the field it sets.
``test_anything_the_model_accepts_runs`` drops both and draws whatever the
model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

from app.constants import value as C
from app.engine import simulate
from app.main import app
from app.models import (
    CPU_TDP_TIERS,
    DIMM_COUNTS,
    PSU_CAPACITIES,
    Environment,
    Scenario,
    SimEvent,
    Workload,
)
from twinkit.proptest import (
    assert_close,
    assert_http_rejects,
    assert_no_negatives,
    assert_rejected,
    assert_replays_identically,
    assert_tick_clock,
    describe,
    invalid_payloads,
    known_failures,
    like,
    model_strategy,
    property_settings,
    regression_params,
    scenarios,
)

# Long enough to see the 60 s boost window end, a PSU trip and a thermal
# runaway; short enough that 200 scenarios, each run twice, take seconds.
MAX_TICKS = 400

# Fields the model leaves unbounded and validates as rules instead.
DOMAIN = {
    "ServerConfig.cpu_tdp_w": st.sampled_from(CPU_TDP_TIERS),
    "ServerConfig.dimms": st.sampled_from(DIMM_COUNTS),
    "ServerConfig.psu_capacity_w": st.sampled_from(PSU_CAPACITIES),
    # ge=0 in the model with no ceiling; the largest chassis has 24 bays.
    "ServerConfig.drives": st.integers(0, 24),
}

FAN = st.integers(0, int(C("fan_count")) - 1)

# What each event sets, and so what range its payload has.
ACTIONS = {
    "set-workload": {"workload": model_strategy(Workload)},
    "kill-fan": {"index": FAN},
    "restore-fan": {"index": FAN},
    "kill-psu": {},
    "set-inlet": {"value": like(Environment, "inlet_c")},
    "set-recirculation": {"value": like(Environment, "recirculation_pct").map(float)},
    "set-blocked-intake": {"value": like(Environment, "blocked_intake_pct").map(float)},
    # DCI-078, aisle mode. Ignored by a fixed-mode run, as the dial is by an
    # aisle-mode one.
    "set-supply-ratio": {"value": like(Environment, "supply_ratio")},
    "set-leak-area": {"value": like(Environment, "leak_area_m2")},
    # TI-104. 0 removes the cap.
    "set-power-cap": {"value": st.one_of(st.just(0.0), st.floats(100, 3000))},
    # DCI-283. What the outage leaves on the UPS; absent reads the room's.
    "cooling-stop": {"index": st.one_of(st.none(), st.integers(0, 2))},
    "cooling-start": {},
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

# Seven component powers are each rounded to 0.1 W independently of the total.
ROUND_TOL = 0.5


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config

    assert_tick_clock(trace, clock="t", duration=scenario.duration_s)
    # Nothing here is a signed quantity: inlet air is 15 °C at the coldest and
    # no part can be colder than the air that reaches it. The one exception is
    # aisle mode's pressure (DCI-078), negative whenever the aisle is starved.
    aisle = scenario.environment.recirculation_mode == "aisle"
    assert_no_negatives(trace, clock="t",
                        signed=(("aisle_pressure_pa",) if aisle else ())
                        # Cap minus wall watts: negative is the excess.
                        + (("cap_headroom_w",)
                           if hasattr(trace[0], "cap_headroom_w") else ())
                        # DCI-283: the water sits a fixed 12 K and 17 K below
                        # the supply (estimates), so a supply under 17 °C puts
                        # the loop below 0 °C. A known limit of the room model.
                        + (("coil_water_c", "loop_water_c")
                           if hasattr(trace[0], "loop_water_c") else ()))
    if aisle:
        for s in trace:
            # Mass balance of the aisle, to the rounding of four figures.
            assert_close(
                s.aisle_server_m3s + s.bypass_m3s - s.recirc_m3s,
                s.aisle_supply_m3s, 2.1e-4, "aisle mass balance", at=s.t,
            )
            # Exhaust comes in only through a starved aisle, and then the
            # server breathes air no colder than the supply.
            assert (s.recirc_m3s > 0) <= (s.aisle_pressure_pa <= 0), f"t={s.t}"
            assert not (s.recirc_m3s > 0 and s.bypass_m3s > 0), f"t={s.t}"
            # With the cooling units' fans stopped (DCI-283) nothing is
            # supplied and everything breathed is the room's air.
            crah_off = (getattr(s, "cooling", "running") == "stopped"
                        and s.cooling_on_ups == "none")
            assert 0 <= s.recirc_pct and (
                s.recirc_pct < 100 or (crah_off and s.recirc_pct == 100)
            ), f"t={s.t}: recirculation {s.recirc_pct}%"

    was_on = True
    psus = cfg.psu_count
    prev_status: tuple | list = ()
    for s in trace:
        # THE identity: the component powers sum to the DC total.
        parts = (
            s.cpu_power_w + s.gpu_power_w + s.dimm_power_w + s.drive_power_w
            + s.io_power_w + s.platform_power_w + s.fan_power_w
        )
        assert_close(parts, s.dc_power_w, ROUND_TOL, "component powers vs DC total", at=s.t)

        if not was_on:
            # A server that was dark at the end of the last tick draws nothing.
            assert not s.powered_on, f"t={s.t}: power came back with no event that restores it"
            assert s.dc_power_w == 0 and s.ac_power_w == 0, f"t={s.t}: a dark server draws power"
            assert s.air_heat_w == 0 and s.delta_t_c == 0, f"t={s.t}: a dark server heats air"
        elif s.dc_power_w > 0:
            # Wall power is DC over efficiency, and conversion always loses.
            assert 0 < s.psu_efficiency < 1, f"t={s.t}: efficiency {s.psu_efficiency}"
            # Under hot spare a sleeping supply adds its own draw at the
            # wall (DCI-065); in every other tick the term is zero.
            # On the tick the server goes dark, the statuses already read
            # "off" while the watts are the ones it drew before the trip, so
            # the supply that slept on the last tick is the one that counts
            # (found by DCI-078's new draws; the engine is unchanged).
            status = getattr(s, "psu_status", ())
            if not s.powered_on:
                status = prev_status
            sleep_w = cfg.psu_sleep_w if "asleep" in status else 0.0
            assert_close(
                s.ac_power_w, s.dc_power_w / s.psu_efficiency + sleep_w, 1.0,
                "wall power vs DC / efficiency + sleep draw", at=s.t,
            )
            assert s.ac_power_w > s.dc_power_w, f"t={s.t}: no conversion loss"

        if s.powered_on:
            # Heat balance on the air: the exhaust rise is the heat the air
            # received over mass flow times cp. The tolerance is the rounding
            # of the three reported figures, nothing more.
            assert s.mass_flow_kgps > 0, f"t={s.t}: powered on with no air mass flow"
            rise = s.air_heat_w / (s.mass_flow_kgps * C("air_cp"))
            tol = 0.02 + rise * (5.1e-6 / s.mass_flow_kgps) + 0.051 / (
                s.mass_flow_kgps * C("air_cp")
            )
            assert_close(s.delta_t_c, rise, tol, "exhaust rise vs air heat / (m_dot cp)", at=s.t)
        assert_close(
            s.exhaust_c, s.inlet_effective_c + s.delta_t_c, 0.021,
            "exhaust vs inlet + rise", at=s.t,
        )

        # Bounded quantities stay in their ranges.
        assert 0 <= s.fan_rpm_pct <= 100, f"t={s.t}: fan speed {s.fan_rpm_pct}%"
        assert 0 <= s.perf_lost_pct <= 90, f"t={s.t}: performance lost {s.perf_lost_pct}%"
        assert 0 <= s.alive_fans <= C("fan_count"), f"t={s.t}: {s.alive_fans} fans"
        # No event repairs a PSU: the count only falls.
        assert 0 <= s.alive_psus <= psus, f"t={s.t}: PSUs rose to {s.alive_psus}"
        psus = s.alive_psus
        was_on = s.powered_on
        prev_status = getattr(s, "psu_status", ())

    # The summary is the trace, summarised.
    assert_close(summary.peak_dc_w, max(s.dc_power_w for s in trace), 0.11, "peak DC")
    assert_close(summary.peak_ac_w, max(s.ac_power_w for s in trace), 0.11, "peak AC")
    assert summary.throttle_seconds == sum(
        1 for s in trace if s.cpu_throttling or s.gpu_throttling
    )
    assert summary.shutdown == (not trace[-1].powered_on)
    assert bool(summary.shutdown_reason) == summary.shutdown or not summary.shutdown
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


@pytest.mark.xfail(
    strict=True,
    raises=ZeroDivisionError,
    reason=(
        "finding 2026-12-05: ServerConfig.psu_capacity_w is unbounded in the "
        "model, and 0 W with two PSUs in 1+1 divides by zero in the engine. "
        "Saved as regressions/psu-capacity-zero.json. The engine is not this "
        "test's to change; remove the mark when the model bounds the field."
    ),
)
@property_settings()
@known_failures(__file__, "accepted-runs", Scenario)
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
