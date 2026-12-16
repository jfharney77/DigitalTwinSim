"""The -48 V battery feed (TI-042): constant power behind a cable, and two
shutdown thresholds measured at two different places."""

from __future__ import annotations

import pytest

from app.constants import value as C
from app.engine import dropout_battery_v, simulate, supply_voltage_v
from app.models import Environment, Scenario, ServerConfig, SimEvent
from app.presets import CELL_SITE, FULL, GUIDED_SCENARIOS
from app.spares import plan


def run(cable_ohm: float, *, start_pct: float = 12, duration_s: int = 3600,
        events: list[SimEvent] | None = None):
    config = CELL_SITE.model_copy(update={
        "feed": "dc48", "cable_ohm": cable_ohm, "battery_start_pct": start_pct,
    })
    return simulate(Scenario(
        config=config, workload=FULL, environment=Environment(inlet_c=30),
        duration_s=duration_s, warm_start=True, events=events or [],
    ))


def up(trace):
    return [s for s in trace if s.powered_on]


def test_the_worked_example():
    """800 W behind 0.2 ohm, 40 V minimum: 20 A, 44 V at the battery."""
    assert supply_voltage_v(44.0, 800, 0.2) == pytest.approx(40.0)
    assert 800 / supply_voltage_v(44.0, 800, 0.2) == pytest.approx(20.0)
    assert dropout_battery_v(800, 0.2, 40) == pytest.approx(44.0)
    assert dropout_battery_v(800, 0.2, C("dc_psu_min_v")) > C("dc_disconnect_v")


@pytest.mark.parametrize("cable", [0.0, 0.15, 0.3, 0.6, 1.0])
def test_battery_watts_are_supply_watts_plus_cable_loss_every_tick(cable):
    trace, _, _ = run(cable, duration_s=1200)
    for s in trace:
        battery_w = s.battery_voltage_v * s.input_current_a
        # Rounding: current 0.01 A, voltage 1 mV, watts 0.1 and 0.01.
        assert battery_w == pytest.approx(s.ac_power_w + s.cable_loss_w, abs=0.5), s.t
        assert s.cable_loss_w == pytest.approx(s.input_current_a ** 2 * cable, abs=0.2)


def test_current_rises_monotonically_through_a_constant_load_discharge():
    trace, _, _ = run(0.3)
    on = up(trace)
    amps = [s.input_current_a for s in on]
    assert all(b >= a for a, b in zip(amps, amps[1:]))
    assert amps[-1] > amps[0]
    watts = [s.ac_power_w for s in on]
    assert max(watts) - min(watts) < 1.0, "the load is constant"


def test_with_no_cable_the_disconnect_acts_first_and_nothing_is_stranded():
    trace, log, summary = run(0.0)
    assert summary.shutdown_reason == "site low-voltage disconnect opened"
    assert summary.stranded_pct == 0
    assert trace[-1].battery_voltage_v <= C("dc_disconnect_v")
    assert trace[-1].input_voltage_v == 0
    assert not any("dropped out" in e.message for e in log)
    assert all(s.input_voltage_v > C("dc_psu_min_v") for s in up(trace))


def test_doubling_the_cable_shortens_runtime_and_widens_the_stranded_band():
    short_t, _, short = run(0.15)
    long_t, _, long_ = run(0.3)
    assert len(up(long_t)) < len(up(short_t))
    assert long_.stranded_pct > short.stranded_pct > 0
    assert long_.battery_dropout_v > short.battery_dropout_v > C("dc_disconnect_v")
    # The supply gave up while the battery was above the disconnect.
    assert long_t[-1].battery_voltage_v > C("dc_disconnect_v")
    assert long_.shutdown_reason == "supply input below its minimum on battery"


def test_more_than_the_cable_can_carry_is_a_shutdown_with_its_own_line():
    trace, log, summary = run(1.0)
    assert not trace[0].powered_on
    assert trace[0].dc_power_w == trace[0].ac_power_w == trace[0].input_current_a == 0
    assert summary.shutdown_reason == "cable cannot deliver the load"
    assert any("V^2 / 4R" in e.message for e in log)
    assert summary.stranded_pct > 0


def test_a_line_sag_does_nothing_on_battery():
    sag = [SimEvent(at_s=100, action="voltage-sag", value=10, seconds=10)]
    trace, log, _ = run(0.1, duration_s=300, events=sag)
    assert all(s.powered_on for s in trace)
    assert any("runs from the battery" in e.message for e in log)


def test_the_long_cable_scenario_does_what_its_narration_says():
    scenario = next(g.scenario for g in GUIDED_SCENARIOS if g.id == "long-cable")
    trace, _, summary = simulate(scenario)
    dropped = next(s for s in trace if not s.powered_on)
    assert dropped.t == pytest.approx(970, abs=10)
    assert dropped.battery_voltage_v == pytest.approx(44.4, abs=0.05)
    assert summary.stranded_pct == pytest.approx(6.1, abs=0.1)


def test_ac_answers_carry_no_battery_field():
    trace, _, summary = simulate(Scenario(config=CELL_SITE, workload=FULL, duration_s=30))
    state = trace[-1].model_dump(by_alias=True)
    assert not {"inputVoltageV", "batteryVoltageV", "batteryPct", "cableLossW"} & set(state)
    assert not {"batteryDropoutV", "strandedPct"} & set(summary.model_dump(by_alias=True))
    assert not {"feed", "cableOhm"} & set(ServerConfig(cable_ohm=0.5).model_dump(by_alias=True))


def test_the_spares_planner_does_not_run_the_battery_down():
    config = CELL_SITE.model_copy(update={"feed": "dc48", "battery_ah": 1, "battery_start_pct": 5})
    kit = plan(Scenario(config=config, workload=FULL))
    assert not any(p.degraded.shutdown for p in kit.parts if p.part == "fan")
