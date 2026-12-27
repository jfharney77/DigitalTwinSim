"""TI-031: dust takes airflow at any fan speed, so a clogged machine gets
louder and, near its thermal ceiling, slower. Cleaning undoes both."""

from __future__ import annotations

import math

import pytest

from app.constants import value as C
from app.engine import simulate, steady_air_c, thermal_budget_w
from app.models import Environment, Scenario, SimEvent, Workload
from app.presets import AAA, AW_DESKTOP, AW_LAPTOP, GUIDED_SCENARIOS, STRESS


def _run(dust, workload=AAA, config=AW_LAPTOP, duration=900, events=(), **env):
    return simulate(Scenario(
        config=config, workload=workload, duration_s=duration,
        environment=Environment(dust_pct=dust, **env), events=list(events),
    ))


def _silicon(s):
    return s.cpu_power_w + s.gpu_power_w + s.npu_power_w


def _fan_dba(s):
    """The fan alone: the meter's reading with the room taken back out."""
    return 10 * math.log10(10 ** (s.noise_dba / 10) - 10 ** (C("room_dba") / 10))


def test_no_dust_is_absent_from_the_wire():
    env = Environment().model_dump(by_alias=True)
    assert "dustPct" not in env and "dust_pct" not in env
    trace, _, summary = _run(0)
    assert "airflowPct" not in trace[-1].model_dump(by_alias=True)
    wire = summary.model_dump(by_alias=True)
    assert "extraNoiseDb" not in wire and "sustainedLostW" not in wire
    assert _run(0) == simulate(Scenario(config=AW_LAPTOP, workload=AAA, duration_s=900))


def test_below_full_speed_the_temperature_holds_and_the_fan_turns_faster():
    """10 % dust keeps this load under the lowered budget: the clean
    temperature, at higher speed and more noise, with no watts lost."""
    clean, dusty = _run(0)[0][-1], _run(10)[0][-1]
    assert dusty.fan_rpm_pct < 100
    assert dusty.gpu_temp_c == pytest.approx(clean.gpu_temp_c, abs=0.5)
    assert dusty.cpu_temp_c == pytest.approx(clean.cpu_temp_c, abs=0.5)
    assert dusty.fan_rpm_pct > clean.fan_rpm_pct
    assert dusty.airflow_pct == pytest.approx(clean.fan_rpm_pct, abs=0.3)
    assert dusty.noise_dba > clean.noise_dba
    assert _silicon(dusty) == pytest.approx(_silicon(clean), abs=0.1)


@pytest.mark.parametrize("mode", ["integral", "pi"])
def test_equal_airflow_at_20_percent_loss_is_4_85_db_louder(mode):
    cfg = AW_LAPTOP.model_copy(update={"fan_controller": mode})
    wl = Workload(cpu_pct=55, gpu_pct=90)     # under the budget even when dusty
    clean, dusty = _run(0, wl, cfg)[0][-1], _run(20, wl, cfg)[0][-1]
    assert dusty.airflow_pct == pytest.approx(clean.fan_rpm_pct, abs=0.3)
    assert _fan_dba(dusty) - _fan_dba(clean) == pytest.approx(4.85, abs=0.1)


def test_the_steady_state_helper_needs_the_same_air_not_the_same_speed():
    assert steady_air_c(22, 40, 50, 0.8) == pytest.approx(steady_air_c(22, 40, 40))


def test_at_full_load_sustained_watts_fall_as_dust_rises():
    watts = [_silicon(_run(d, STRESS)[0][-1]) for d in (0, 10, 20, 30, 40, 50, 60)]
    # Never up; and down at every step once the lowered budget is under what
    # the load asks (this build's full load sits 10 % under its clean budget).
    assert all(b <= a for a, b in zip(watts, watts[1:])), watts
    assert all(b < a for a, b in zip(watts[1:], watts[2:])), watts


def test_the_budget_scales_by_the_airflow_to_the_exponent():
    clean = thermal_budget_w(AW_LAPTOP, Environment())
    dusty = thermal_budget_w(AW_LAPTOP, Environment(dust_pct=30))
    assert dusty == pytest.approx(clean * 0.7 ** C("dust_budget_exponent"))
    tower = Environment(dust_pct=30)
    assert thermal_budget_w(AW_DESKTOP, tower) == thermal_budget_w(AW_DESKTOP, Environment())


def test_cleaning_restores_the_clean_steady_state():
    events = [SimEvent(at_s=600, action="clean-filter")]
    clean = _run(0, duration=1200)[0][-1]
    trace, log, _ = _run(30, duration=1200, events=events)
    end = trace[-1]
    for field in ("cpu_power_w", "gpu_power_w", "fan_rpm_pct", "noise_dba",
                  "cpu_temp_c", "gpu_temp_c"):
        assert getattr(end, field) == pytest.approx(getattr(clean, field), abs=0.3), field
    assert end.airflow_pct == end.fan_rpm_pct
    assert any(e.t == 600 and "cleaned" in e.message for e in log)


def test_the_summary_compares_with_the_clean_run():
    trace, _, summary = _run(30)
    clean = _run(0)[0]
    lost = sum(_silicon(c) - _silicon(d) for c, d in zip(clean[-60:], trace[-60:])) / 60
    assert summary.sustained_lost_w == pytest.approx(lost, abs=0.1)
    louder = sum(d.noise_dba - c.noise_dba for c, d in zip(clean[-60:], trace[-60:])) / 60
    assert summary.extra_noise_db == pytest.approx(louder, abs=0.1)
    assert _run(10)[2].sustained_lost_w == 0 and _run(10)[2].extra_noise_db > 0


def test_the_guided_scenario_quotes_what_the_engine_does():
    g = next(x for x in GUIDED_SCENARIOS if x.id == "dusty-after-two-years")
    trace, _, summary = simulate(g.scenario)
    clean = _run(0, duration=1200)[0]
    before, end = trace[599], trace[-1]
    assert round(before.fan_rpm_pct) == 72 and round(clean[599].fan_rpm_pct) == 50
    assert round(before.cpu_power_w) == 23 and end.cpu_power_w == 55
    assert round(before.gpu_temp_c) == 80
    assert round(thermal_budget_w(g.scenario.config, g.scenario.environment)) == 163
    assert round(thermal_budget_w(g.scenario.config, Environment())) == 217
    assert summary.extra_noise_db == 7.7
    assert before.fps_proxy == clean[599].fps_proxy
