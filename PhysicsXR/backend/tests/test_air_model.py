"""Air density from the site and the inlet (DCI-320): the opt-in
``Environment.air_model = "ideal-gas"``. The default keeps the constant every
earlier trace was built on, now named in ``twinkit.air``."""

from __future__ import annotations

import pytest

from app.constants import CONSTANTS, value as C
from app.engine import _air_density, _airflow_kgps, simulate
from app.models import Environment, Scenario
from app.presets import CELL_SITE, RAN
from app.validation import validate
from twinkit import air


def test_the_constants_are_twinkits_and_unchanged():
    assert C("air_density_sl") == air.CONSTANT_DENSITY == 1.2
    assert C("altitude_density_per_km") == air.CONSTANT_LAPSE_PER_KM == 0.09
    assert not CONSTANTS["air_density_sl"].estimated
    for h in (0, 1609, 2500, 3000):
        assert _air_density(Environment(altitude_m=h)) == air.constant_density(h)


def test_constant_is_the_default_and_sends_nothing_new():
    assert Environment().air_model == "constant"
    assert "airModel" not in Environment().model_dump(by_alias=True)
    assert Environment(air_model="ideal-gas").model_dump(by_alias=True)["airModel"] == "ideal-gas"
    assert not any(v.rule_id == "air-ideal-gas" for v in validate(Scenario()))


def test_ideal_gas_at_20_c_and_sea_level_is_the_constant_within_half_a_percent():
    ideal = _air_density(Environment(inlet_c=20, air_model="ideal-gas"))
    assert ideal == pytest.approx(1.2041, abs=5e-5)
    assert abs(ideal / C("air_density_sl") - 1) < 0.005


@pytest.mark.parametrize("inlet, change_pct", [(55.0, 11.6), (-25.0, -15.6)])
def test_the_exhaust_rise_at_the_same_power_and_fan_speed(inlet, change_pct):
    """The item's acceptance figure: 11.6 % larger at 55 °C, smaller at
    −25 °C (by 15.6 %), with the same watts and the same rpm."""
    const = Environment(inlet_c=inlet)
    ideal = Environment(inlet_c=inlet, air_model="ideal-gas")
    m_c, cfm_c = _airflow_kgps(CELL_SITE, const, 60.0, 4, 0.0)
    m_i, cfm_i = _airflow_kgps(CELL_SITE, ideal, 60.0, 4, 0.0)
    assert cfm_i == cfm_c
    rise_ratio = m_c / m_i  # ΔT = P / (ṁ cp)
    assert (rise_ratio - 1) * 100 == pytest.approx(change_pct, abs=0.05)


def test_a_hot_run_on_ideal_gas_needs_more_fan():
    sc = Scenario(config=CELL_SITE, workload=RAN, environment=Environment(inlet_c=45),
                  duration_s=600, warm_start=True)
    const, _, _ = simulate(sc)
    ideal, _, _ = simulate(sc.model_copy(update={
        "environment": sc.environment.model_copy(update={"air_model": "ideal-gas"})}))
    assert ideal[-1].fan_rpm_pct > const[-1].fan_rpm_pct
    v = next(x for x in validate(sc.model_copy(update={
        "environment": Environment(air_model="ideal-gas")})) if x.rule_id == "air-ideal-gas")
    assert v.level == "ok"
