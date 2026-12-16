"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). The model leaves three configuration fields without
bounds and checks them as validation rules instead, so their domains are
stated in ``DOMAIN`` below; and an event's payload has no bounds at all, so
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
from app.engine import FAN_CEILING_PCT, double_wide_cards, fan_wall, simulate
from app.main import app
from app.models import (
    DIMM_COUNTS,
    PLATFORM_TDP_TIERS,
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

# Long enough to see the boost window end, a brownout trip and a thermal
# runaway. A warm start also settles 600 s before tick zero, so this stays
# modest to keep 200 scenarios, each run twice, inside the budget.
MAX_TICKS = 300

# Fields the model leaves unbounded and validates as rules instead. The TDP
# rule is per platform; the engine runs either platform's parts, so the
# domain is every tier there is.
DOMAIN = {
    "ServerConfig.cpu_tdp_w": st.sampled_from(
        sorted({w for tiers in PLATFORM_TDP_TIERS.values() for w in tiers})
    ),
    "ServerConfig.dimms": st.sampled_from(DIMM_COUNTS),
    "ServerConfig.psu_capacity_w": st.sampled_from(PSU_CAPACITIES),
}

# Fan indices up to the largest fan wall (the XR7620's six). A kill aimed at
# a fan a four-fan sled does not have still takes one fan out, as it always
# has for any index the engine is handed.
FAN = st.integers(0, int(C("xr7620_fan_count")) - 1)

# What each event sets, and so what range its payload has.
ACTIONS = {
    "set-workload": {"workload": model_strategy(Workload)},
    "kill-fan": {"index": FAN},
    "restore-fan": {"index": FAN},
    "kill-psu": {},
    "set-inlet": {"value": like(Environment, "inlet_c")},
    "set-filter-months": {"value": like(Environment, "filter_months")},
    "clean-filter": {},
    # Percent of nominal feed voltage, for a number of seconds (the engine
    # defaults to 10 s when none is given).
    "voltage-sag": {
        "value": st.floats(0, 100, allow_nan=False),
        "seconds": st.one_of(st.none(), st.floats(1, 120, allow_nan=False)),
    },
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

# Eight component powers are each rounded to 0.1 W independently of the total.
ROUND_TOL = 0.5

# Celsius readings: ambient goes down to -25 degC out here.
SIGNED = (
    "inlet_effective_c", "cpu_temp_c", "accel_temp_c", "gpu_temp_c", "drive_temp_c",
    "exhaust_c", "region_temps",
)


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config

    assert_tick_clock(trace, clock="t", duration=scenario.duration_s)
    assert_no_negatives(trace, clock="t", signed=SIGNED)

    # No event changes the altitude, so air density is the scenario's.
    density = C("air_density_sl") * (
        1.0 - C("altitude_density_per_km") * scenario.environment.altitude_m / 1000.0
    )
    kg_per_cfm = C("cfm_to_m3s") * density
    cp = C("air_cp")
    nominal_v = C("psu_input_nominal_v")

    was_on = True
    psus = cfg.psu_count
    fans, fan_pmax_w, _ = fan_wall(cfg)
    for s in trace:
        # THE identity: the component powers sum to the DC total.
        parts = (
            s.cpu_power_w + s.accel_power_w + s.dimm_power_w + s.drive_power_w
            + s.io_power_w + s.platform_power_w + s.fan_power_w + s.gpu_power_w
        )
        assert_close(parts, s.dc_power_w, ROUND_TOL, "component powers vs DC total", at=s.t)

        if not was_on:
            # A sled that was dark at the end of the last tick draws nothing.
            assert not s.powered_on, f"t={s.t}: power came back with no event that restores it"
            assert s.dc_power_w == 0 and s.ac_power_w == 0, f"t={s.t}: a dark sled draws power"
            assert s.input_current_a == 0, f"t={s.t}: a dark sled draws current"
        if s.dc_power_w > 0:
            # Wall power is DC over efficiency, and conversion always loses.
            assert 0 < s.psu_efficiency < 1, f"t={s.t}: efficiency {s.psu_efficiency}"
            assert_close(
                s.ac_power_w, s.dc_power_w / s.psu_efficiency, 1.0,
                "wall power vs DC / efficiency", at=s.t,
            )
            assert s.ac_power_w > s.dc_power_w, f"t={s.t}: no conversion loss"

            # The brownout arithmetic: constant power, so current = P / V.
            if cfg.feed == "ac":
                assert s.input_v_pct >= C("brownout_deep_cutoff_pct") - 0.05, (
                    f"t={s.t}: running at {s.input_v_pct}% feed, below ride-through"
                )
                input_v = nominal_v * s.input_v_pct / 100.0
                amps = s.ac_power_w / input_v
                assert_close(
                    s.input_current_a, amps,
                    0.006 + 0.051 / input_v + amps * 0.051 / s.input_v_pct,
                    "input current vs wall power / feed voltage", at=s.t,
                )
            else:
                # TI-042: battery watts are supply watts plus I^2 R.
                assert_close(
                    s.battery_voltage_v * s.input_current_a,
                    s.ac_power_w + s.cable_loss_w,
                    0.1 + 0.006 * s.battery_voltage_v + 0.001 * s.input_current_a,
                    "battery watts vs supply watts + cable loss", at=s.t,
                )
                if s.powered_on:
                    assert s.input_voltage_v >= C("dc_psu_min_v")
                    assert s.battery_voltage_v > C("dc_disconnect_v")

            # Heat balance on the air. The exhaust rise is (DC minus what the
            # CPU and accelerator masses are storing) over mass flow times cp,
            # and a mass stores or returns at most its own power: so the rise
            # is bracketed by (DC -/+ CPU and accelerator watts) / (m_dot cp).
            # Margins are the rounding of the reported figures only.
            m_lo = max(s.airflow_cfm - 0.05, 1.0) * kg_per_cfm
            m_hi = max(s.airflow_cfm + 0.05, 1.0) * kg_per_cfm
            swing = s.cpu_power_w + s.accel_power_w + s.gpu_power_w
            top = (s.dc_power_w + swing + 0.2) / (m_lo * cp) + 0.011
            bottom = max(0.0, s.dc_power_w - swing - 0.2) / (m_hi * cp) - 0.011
            assert bottom <= s.delta_t_c <= top, (
                f"t={s.t}: exhaust rise {s.delta_t_c} K outside "
                f"[{bottom:.3f}, {top:.3f}] for {s.dc_power_w} W in {s.airflow_cfm} CFM"
            )
        else:
            assert s.delta_t_c == 0, f"t={s.t}: air heated with no power"
        assert_close(
            s.exhaust_c, s.inlet_effective_c + s.delta_t_c, 0.021,
            "exhaust vs inlet + rise", at=s.t,
        )

        # Bounded quantities stay in their ranges.
        assert 0 <= s.fan_rpm_pct <= 100, f"t={s.t}: fan speed {s.fan_rpm_pct}%"
        assert 0 <= s.perf_lost_pct <= 90, f"t={s.t}: performance lost {s.perf_lost_pct}%"
        assert 0 <= s.accel_perf_lost_pct <= 90, f"t={s.t}: accel lost {s.accel_perf_lost_pct}%"
        assert 0 <= s.fouling_pct <= 100 * C("fouling_cap"), f"t={s.t}: fouling {s.fouling_pct}%"
        assert 0 <= s.alive_fans <= fans, f"t={s.t}: {s.alive_fans} fans"
        # DCI-071: a clean filter never costs more fan power than a dirty
        # one, costs the same when there is no dust, and the fans are at
        # their cap only when they draw their full power.
        assert s.fan_power_clean_w <= s.fan_power_w, (
            f"t={s.t}: clean-filter fan power {s.fan_power_clean_w} W above "
            f"the actual {s.fan_power_w} W"
        )
        if s.fouling_pct == 0:
            assert s.fan_power_clean_w == s.fan_power_w, f"t={s.t}: dust watts with no dust"
        full_w = s.alive_fans * fan_pmax_w
        if s.fan_ceiling:
            # The tick a supply trips still records that tick's figures.
            assert s.powered_on or was_on or s.dc_power_w == 0
            assert s.fan_power_w >= full_w * (FAN_CEILING_PCT / 100) ** 3 - 0.06, (
                f"t={s.t}: fans flagged at the cap drawing {s.fan_power_w} W of {full_w} W"
            )
        elif s.dc_power_w > 0:
            assert s.fan_power_w < full_w * (FAN_CEILING_PCT / 100) ** 3 + 0.06, (
                f"t={s.t}: fans at {s.fan_power_w} W of {full_w} W and not flagged at the cap"
            )
        # DCI-107: double-width cards draw power only where there is a bay.
        if not double_wide_cards(cfg):
            assert s.gpu_power_w == 0 and not s.gpu_throttling, f"t={s.t}: card watts with no card"
        assert 0 <= s.gpu_perf_lost_pct <= 90, f"t={s.t}: card lost {s.gpu_perf_lost_pct}%"
        assert s.gpu_throttling == (s.gpu_perf_lost_pct > 0), f"t={s.t}: card throttle flag vs clamp"
        assert s.cpu_throttling == (s.perf_lost_pct > 0), f"t={s.t}: throttle flag vs clamp"
        if cfg.drive_type == "ssd" or cfg.drives == 0:
            assert s.storage_perf_lost_pct == 0, f"t={s.t}: vibration taxed a drive with no heads"
        if not cfg.accels_single_wide:
            assert s.accel_power_w == 0, f"t={s.t}: accelerator watts with none fitted"
        # No event repairs a PSU: the count only falls.
        assert 0 <= s.alive_psus <= psus, f"t={s.t}: PSUs rose to {s.alive_psus}"
        psus = s.alive_psus
        was_on = s.powered_on

    # The summary is the trace, summarised.
    assert_close(summary.peak_dc_w, max(s.dc_power_w for s in trace), 0.11, "peak DC")
    assert_close(summary.peak_ac_w, max(s.ac_power_w for s in trace), 0.11, "peak AC")
    assert summary.throttle_seconds == sum(
        1 for s in trace if s.cpu_throttling or s.accel_throttling or s.gpu_throttling
    )
    assert summary.shutdown == (not trace[-1].powered_on)
    assert summary.steady_dc_w == trace[-1].dc_power_w
    assert bool(summary.shutdown_reason) or not summary.shutdown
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
        "model, and 0 W with two PSUs in 1+1 divides by zero in the engine "
        "(engine.py, the PSU load fraction). Saved as "
        "regressions/psu-capacity-zero.json. The engine is not this test's "
        "to change; remove the mark when the model bounds the field."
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
