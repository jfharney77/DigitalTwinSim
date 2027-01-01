"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). The model leaves six configuration fields without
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
from hypothesis import Phase, given, settings
from hypothesis import strategies as st

from app.constants import value as C
from app.engine import gpu_count, simulate
from app.main import app
from app.models import (
    CPU_TDP_TIERS,
    PCIE_GPU_TDP,
    SHELF_KW,
    SXM_GPU_TDP,
    Environment,
    Scenario,
    SimEvent,
    SystemConfig,
    Workload,
)
from twinkit import fluids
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
    model_strategy,
    property_settings,
    regression_params,
    scenarios,
)

# The coolant loop's time constant is 60 s; an overcurrent trip and a
# throttle both land well inside 400 s, and 200 scenarios run twice in seconds.
MAX_TICKS = 400

# Fields the model leaves unbounded and validates as rules instead.
DOMAIN = {
    "SystemConfig.cpu_tdp_w": st.sampled_from(CPU_TDP_TIERS),
    "SystemConfig.pcie_gpu_tdp_w": st.sampled_from(PCIE_GPU_TDP),
    "SystemConfig.sxm_gpu_tdp_w": st.sampled_from(SXM_GPU_TDP),
    "SystemConfig.shelf_capacity_kw": st.sampled_from(SHELF_KW),
    # No tier list in the model: the presets ship 2800, 2900 and 3200 W
    # supplies, and smaller ones are what makes the overcurrent rule fire.
    "SystemConfig.psu_capacity_w": st.sampled_from([1400, 2400, 2800, 2900, 3200]),
    # Read only by the validation rules, never by the engine.
    "SystemConfig.manifold_capacity_lpm": st.integers(100, 300),
}

# What each event sets, and so what range its payload has.
ACTIONS = {
    "set-workload": {"workload": model_strategy(Workload)},
    "set-inlet": {"value": like(Environment, "inlet_c")},
    "set-data-feed": {"value": like(Workload, "data_feed_pct").map(float)},
    "set-coolant-supply": {"value": like(SystemConfig, "coolant_supply_c")},
    # Fraction of flow lost; the engine clamps to 0–0.9.
    "degrade-pump": {"value": st.floats(0, 1, allow_nan=False)},
    # A tray index; one past the largest rack is ignored by the engine.
    "restrict-tray": {"index": st.integers(0, 18)},
    "kill-psu": {},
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


def _oversubscribed(scenario: Scenario) -> Scenario:
    """The same scenario as an XE9680 flat out on 1400 W supplies: it trips
    on overcurrent, which is the tick the balance below is about."""
    return scenario.model_copy(update={
        "config": scenario.config.model_copy(
            update={"product": "xe9680", "psu_capacity_w": 1400}
        ),
        "workload": scenario.workload.model_copy(update={"gpu_pct": 100, "cpu_pct": 100}),
        "events": [],
    })


TRIPPING = SCENARIOS.map(_oversubscribed)

# Six component powers are each rounded to 0.1 W independently of the total.
ROUND_TOL = 0.4
WATER_CP = 4186.0  # J/(kg·K), written out: the ΔT check must not borrow the engine's
COOLANT_TAU = 60.0


# For a property that is a known, saved finding: enough draws to fail, and no
# shrinking, because the shrunk example is already in tests/regressions/.
KNOWN_FINDING = settings(
    property_settings(25), phases=[Phase.explicit, Phase.generate],
)


def _parts(s) -> float:
    return (
        s.cpu_power_w + s.gpu_power_w + s.nic_power_w + s.base_power_w
        + s.fan_power_w + s.pump_power_w
    )


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config
    liquid = cfg.product == "xe9712"
    n_gpu = gpu_count(cfg)
    air_share = C("residual_air_fraction")

    assert_tick_clock(trace, clock="t", duration=scenario.duration_s)
    # Every number is an amount or a reading at or above the 15 °C / 17 °C
    # model minima.
    assert_no_negatives(trace, clock="t")
    assert_monotone(trace, ["gpu_hours_wasted"], clock="t")

    # Replay the one dial the ledger needs and the trace does not carry.
    events = sorted(scenario.events, key=lambda e: e.at_s)
    ei = 0
    gpu_pct = scenario.workload.gpu_pct
    was_on = True
    psus = None
    prev_return = cfg.coolant_supply_c
    prev_wasted = 0.0
    for s in trace:
        while ei < len(events) and events[ei].at_s <= s.t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-workload" and ev.workload is not None:
                gpu_pct = ev.workload.gpu_pct

        # No event repairs a PSU: the count only falls.
        assert s.alive_psus >= 0 and (psus is None or s.alive_psus <= psus), f"t={s.t}: PSUs rose"
        psus = s.alive_psus

        if not was_on:
            # A system that was dark at the end of the last tick draws nothing.
            assert not s.powered_on, f"t={s.t}: power came back with no event that restores it"
            assert s.dc_power_w == 0 and s.ac_power_w == 0 and _parts(s) == 0, f"t={s.t}: dark but drawing"
            assert s.liquid_watts == 0 and s.air_watts == 0, f"t={s.t}: a dark system makes heat"
            assert s.tokens_per_s == 0 and s.effective_gpu_util_pct == 0, f"t={s.t}: dark but working"
            assert s.gpu_hours_wasted == prev_wasted, f"t={s.t}: a dark system wastes GPU hours"
            assert s.coolant_return_c == s.coolant_supply_c and s.coolant_delta_t_c == 0
            prev_return = s.coolant_return_c
            continue

        if s.powered_on:
            # The component powers sum to the DC total. (The tick on which
            # the system powers off is checked on its own below.)
            assert_close(_parts(s), s.dc_power_w, ROUND_TOL, "component powers vs DC total", at=s.t)

        # Wall power is DC over efficiency, and conversion always loses.
        assert 0 < s.psu_efficiency < 1, f"t={s.t}: efficiency {s.psu_efficiency}"
        assert_close(
            s.ac_power_w, s.dc_power_w / s.psu_efficiency,
            0.11 + s.dc_power_w * 5.5e-5 / s.psu_efficiency ** 2,
            "wall power vs DC / efficiency", at=s.t,
        )
        assert s.ac_power_w > s.dc_power_w > 0, f"t={s.t}: no conversion loss"

        # THE heat split: liquid + air = DC, every tick.
        assert_close(s.liquid_watts + s.air_watts, s.dc_power_w, 0.16, "liquid + air vs DC", at=s.t)
        if liquid:
            assert_close(s.air_watts, air_share * s.dc_power_w, 0.06, "residual air share", at=s.t)
            # The tray fans that move that air cost a fixed draw per watt of it.
            assert_close(
                s.fan_power_w, C("rack_air_mover_w_per_w") * s.air_watts, 0.06,
                "tray fan power vs air-side heat", at=s.t,
            )
            assert_close(
                s.pump_power_w, C("pump_w_max") * s.flow_lpm / 240.0,
                0.051 + C("pump_w_max") * 0.05 / 240.0 if s.powered_on else float("inf"),
                "pump power vs flow", at=s.t,
            )
            if s.powered_on:
                # Coolant rise is the liquid heat over mass flow times cp
                # (water, as heavy as it is at the supply temperature). Tolerance: the three figures' rounding.
                assert 0 < s.flow_lpm <= cfg.coolant_flow_lpm, f"t={s.t}: flow {s.flow_lpm} L/min"
                m_dot = max(s.flow_lpm, 1.0) / 60.0 * fluids.rho(fluids.WATER, s.coolant_supply_c) / 1000.0
                rise = s.liquid_watts / (m_dot * WATER_CP)
                assert_close(
                    s.coolant_delta_t_c, rise,
                    0.0051 + 0.05 / (m_dot * WATER_CP) + rise * 0.051 / max(s.flow_lpm, 1.0),
                    "coolant ΔT vs liquid heat / (m_dot cp)", at=s.t,
                )
            # The loop's water volume lags: the return moves one tick of a
            # 60 s first-order lag toward supply + ΔT.
            assert_close(
                s.coolant_return_c - prev_return,
                (s.coolant_supply_c + s.coolant_delta_t_c - prev_return) / COOLANT_TAU,
                0.0101 + 0.0101 / COOLANT_TAU,
                "coolant return step vs first-order lag", at=s.t,
            )
            assert s.fan_rpm_pct == C("fan_floor_pct"), f"t={s.t}: a fan wall on a fanless rack"
        else:
            assert s.liquid_watts == 0 and s.pump_power_w == 0 and s.flow_lpm == 0, f"t={s.t}: liquid on an air box"
            assert s.coolant_delta_t_c == 0 and s.coolant_return_c == s.coolant_supply_c
            assert C("fan_floor_pct") <= s.fan_rpm_pct <= 100, f"t={s.t}: fan {s.fan_rpm_pct}%"
        prev_return = s.coolant_return_c

        # Cooling overhead is (fans + pumps) over the IT power they serve.
        it_w = s.dc_power_w - s.fan_power_w - s.pump_power_w
        movers = s.fan_power_w + s.pump_power_w
        assert it_w > 0, f"t={s.t}: no IT power under the cooling"
        assert_close(
            s.cooling_overhead_pct, 100.0 * movers / it_w,
            0.0051 + 100.0 * (0.1 / it_w + movers * 0.15 / it_w ** 2),
            "cooling overhead %", at=s.t,
        )

        # Performance ledger.
        assert s.effective_gpu_util_pct <= gpu_pct + 0.051, f"t={s.t}: delivered more than was asked"
        if s.powered_on:
            assert_close(
                s.tokens_per_s, n_gpu * C("tokens_per_gpu") * s.effective_gpu_util_pct / 100.0,
                0.051 + n_gpu * C("tokens_per_gpu") * 0.00051, "tokens/s vs GPUs × delivered utilization", at=s.t,
            )
            # Wasted GPU-hours grow by the demanded-but-undelivered share.
            assert_close(
                s.gpu_hours_wasted - prev_wasted,
                n_gpu * max(0.0, gpu_pct - s.effective_gpu_util_pct) / 100.0 / 3600.0,
                0.00101 + n_gpu * 0.00051 / 3600.0, "wasted GPU-hours step", at=s.t,
            )
        prev_wasted = s.gpu_hours_wasted

        assert s.gpu_temp_hot_c >= s.gpu_temp_cool_c, f"t={s.t}: hottest GPU below coolest"
        assert 0 <= s.gpus_throttled <= max(n_gpu, 0), f"t={s.t}: {s.gpus_throttled} of {n_gpu} GPUs throttled"
        was_on = s.powered_on

    # The summary is the trace, summarised.
    last = trace[-1]
    assert_close(summary.peak_dc_w, max(s.dc_power_w for s in trace), 0.051, "peak DC")
    assert summary.steady_dc_w == last.dc_power_w
    assert summary.idle_dc_w == trace[0].dc_power_w
    assert_close(summary.peak_tokens_per_s, max(s.tokens_per_s for s in trace), 0.051, "peak tokens/s")
    assert summary.gpu_hours_wasted == last.gpu_hours_wasted
    assert summary.throttle_seconds == sum(1 for s in trace if s.powered_on and s.gpus_throttled)
    assert summary.shutdown == (not last.powered_on)
    assert bool(summary.shutdown_reason) == summary.shutdown
    assert all(0 <= e.t <= scenario.duration_s for e in log)


def check_power_off_tick_balances(scenario: Scenario) -> None:
    """On the tick the system powers off it still drew power for that tick,
    and the component powers must still sum to the DC total."""
    trace, _, _ = simulate(scenario)
    was_on = True
    for s in trace:
        if was_on and not s.powered_on:
            assert_close(
                _parts(s), s.dc_power_w, ROUND_TOL,
                "component powers vs DC total on the power-off tick", at=s.t,
            )
        was_on = s.powered_on


def check_no_region_below_inlet(scenario: Scenario) -> None:
    """Nothing in an air-cooled chassis is colder than the air entering it."""
    trace, _, _ = simulate(scenario)
    inlet = scenario.environment.inlet_c
    for s in trace:
        coldest = min(s.region_temps, key=s.region_temps.get)
        assert s.region_temps[coldest] >= inlet - 0.051, (
            f"t={s.t}: region {coldest!r} at {s.region_temps[coldest]} °C, inlet {inlet} °C"
        )


AIR_NO_EVENTS = SCENARIOS.filter(lambda sc: sc.config.product != "xe9712").map(
    lambda sc: sc.model_copy(update={"events": []})
)


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


# Finding 2026-12-05, fixed the same day with the pace model: the engine
# reported base_power_w as 0 on the tick the system powers off. Saved as
# regressions/power-off-tick-drops-base.json, which now passes.
@KNOWN_FINDING
@given(TRIPPING)
def test_power_balance_holds_on_the_power_off_tick(scenario):
    describe(scenario)
    check_power_off_tick_balances(scenario)


# Finding 2026-12-05, fixed the same day: the DIMM bank was painted at CPU
# temperature minus 20 K with no floor. It is now floored at the inlet. Saved
# as regressions/dimm-colder-than-inlet.json, which now passes.
@KNOWN_FINDING
@given(AIR_NO_EVENTS)
def test_no_region_is_colder_than_the_inlet_air(scenario):
    describe(scenario)
    check_no_region_below_inlet(scenario)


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


@pytest.mark.parametrize("payload", regression_params(__file__, "power-off-tick"))
def test_saved_power_off_tick_regressions(payload):
    check_power_off_tick_balances(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "region-below-inlet"))
def test_saved_region_below_inlet_regressions(payload):
    check_no_region_below_inlet(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))


# Found 2026-12-05 by test_anything_the_model_accepts_runs (in a root run,
# before generation was made independent of import order): the model took a
# negative SXM TDP and PSU capacity, the silicon ran below absolute zero and
# the fatigue model raised OverflowError / ZeroDivisionError. The fields now
# carry a floor of zero, so the payload is refused at the edge instead.
NEGATIVE_TDP = {
    "config": {"product": "xe9680", "cpuTdpW": 0, "pcieGpus": 0, "pcieGpuTdpW": 0,
               "psuCapacityW": -5308, "sxmGpuTdpW": -38477, "nics": 10, "trays": 1,
               "shelfCapacityKw": 0, "manifoldCapacityLpm": 0, "coolantSupplyC": 17.0,
               "coolantFlowLpm": 30},
    "workload": {"gpuPct": 5, "cpuPct": 0, "dataFeedPct": 5},
    "environment": {"inletC": 15.0},
    "durationS": 30,
}


def test_a_negative_tdp_or_capacity_is_refused():
    assert_rejected(Scenario, NEGATIVE_TDP, "negative sxmGpuTdpW and psuCapacityW")
    assert CLIENT.post("/api/simulate", json=NEGATIVE_TDP).status_code == 422
    # The same machine with the signs removed runs.
    fixed = {**NEGATIVE_TDP, "config": {**NEGATIVE_TDP["config"],
                                       "psuCapacityW": 5308, "sxmGpuTdpW": 38477}}
    simulate(Scenario.model_validate(fixed))
