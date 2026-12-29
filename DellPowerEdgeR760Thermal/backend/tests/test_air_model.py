"""Air density from the inlet (DCI-320): the opt-in
``Environment.air_model = "ideal-gas"``. The default keeps the constant every
earlier trace was built on."""

from __future__ import annotations

import pytest

from app.constants import value as C
from app.engine import air_density, simulate
from app.models import Environment, Scenario, ServerConfig, Workload
from app.validation import validate
from twinkit import air


def run(**env):
    trace, _, _ = simulate(Scenario(
        config=ServerConfig(), workload=Workload(cpu_pct=100, mem_pct=80, storage_pct=50),
        environment=Environment(**env), duration_s=600, warm_start=True))
    return trace


def test_constant_is_the_default_and_sends_nothing_new():
    assert "airModel" not in Environment().model_dump(by_alias=True)
    assert Environment(air_model="ideal-gas").model_dump(by_alias=True)["airModel"] == "ideal-gas"
    assert not any(v.rule_id == "air-ideal-gas" for v in validate(Scenario()))
    for h in (0, 1609, 2500, 3000):
        assert air_density(Environment(altitude_m=h)) == air.constant_density(h)


def test_ideal_gas_at_20_c_and_sea_level_is_the_constant_within_half_a_percent():
    ideal = air_density(Environment(inlet_c=20, air_model="ideal-gas"))
    assert abs(ideal / C("air_density_sl") - 1) < 0.005


@pytest.mark.parametrize("altitude, inlet, short_pct", [(0, 22, -0.3), (0, 35, -4.5), (1609, 22, -4.0), (2500, 35, -9.2)])
def test_the_catalog_items_table(altitude, inlet, short_pct):
    """How far the constant mode's exhaust rise sits under the ideal gas's."""
    env = Environment(altitude_m=altitude, inlet_c=inlet)
    ideal = air_density(env.model_copy(update={"air_model": "ideal-gas"}))
    assert (ideal / air_density(env) - 1) * 100 == pytest.approx(short_pct, abs=0.06)


def test_a_hot_run_needs_more_fan_and_the_heat_balance_still_closes():
    const, ideal = run(inlet_c=35), run(inlet_c=35, air_model="ideal-gas")
    assert ideal[-1].fan_rpm_pct > const[-1].fan_rpm_pct
    s = ideal[-1]
    m_dot = s.airflow_cfm * C("cfm_to_m3s") * air.density(0, 35)
    assert s.exhaust_c - 35 == pytest.approx(s.dc_power_w / (m_dot * C("air_cp")), rel=0.02)


def test_recirculated_air_is_as_thin_as_it_is_warm():
    env = Environment(inlet_c=22, air_model="ideal-gas")
    assert air_density(env, 40.0) == air.density(0, 40.0) < air_density(env)


def test_the_note_says_which_air():
    v = next(v for v in validate(Scenario(environment=Environment(air_model="ideal-gas")))
             if v.rule_id == "air-ideal-gas")
    assert v.level == "ok" and "1.2 kg/m³" in v.message
