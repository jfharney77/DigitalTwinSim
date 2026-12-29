"""Air density from the inlet (DCI-320): the opt-in
``Environment.air_model = "ideal-gas"``. The default keeps the constant every
earlier trace was built on."""

from __future__ import annotations

import pytest

from app.constants import value as C
from app.engine import air_density, simulate
from app.models import Environment, Scenario
from app.validation import validate
from twinkit import air


def run(controller="integral", **env):
    base = Scenario()
    return simulate(base.model_copy(update={
        "environment": Environment(**env),
        "config": base.config.model_copy(update={"fan_controller": controller}),
        "duration_s": 600}))[0]


def test_constant_is_the_default_and_sends_nothing_new():
    assert "airModel" not in Environment().model_dump(by_alias=True)
    assert Environment(air_model="ideal-gas").model_dump(by_alias=True)["airModel"] == "ideal-gas"
    assert not any(v.rule_id == "air-ideal-gas" for v in validate(Scenario()))
    assert air_density(Environment(inlet_c=35)) == C("air_density") == 1.2


def test_ideal_gas_at_20_c_is_the_constant_within_half_a_percent():
    assert abs(air_density(Environment(inlet_c=20, air_model="ideal-gas")) / 1.2 - 1) < 0.005


@pytest.mark.parametrize("controller", ["integral", "pi"])
def test_a_hot_chassis_needs_more_fan_and_the_heat_balance_still_closes(controller):
    const = run(controller, inlet_c=35)
    ideal = run(controller, inlet_c=35, air_model="ideal-gas")
    assert ideal[-1].fan_rpm_pct >= const[-1].fan_rpm_pct
    assert ideal != const
    s = ideal[-1]
    m_dot = s.airflow_cfm * C("cfm_to_m3s") * air.density(0, 35)
    assert s.exhaust_c - 35 == pytest.approx(s.dc_power_w / (m_dot * C("air_cp")), abs=0.1)


def test_the_note_says_which_air():
    v = next(v for v in validate(Scenario(environment=Environment(air_model="ideal-gas")))
             if v.rule_id == "air-ideal-gas")
    assert v.level == "ok" and "1.2 kg/m³" in v.message
