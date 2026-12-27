"""The rack coolant reads the shared table, every tick (DCI-125).

Until December 2026 this twin ran on a typed 1.04 kg/L and 3.8 kJ/(kg·K).
It now reads Dow's table for 30 % propylene glycol by volume in
``twinkit/fluids.py`` at the coolant inventory's temperature on every tick.
These tests pin where the figures come from, that nothing here types them,
that the engine really reads them per tick, and how far the move went.
"""

from __future__ import annotations

import pytest

from twinkit import fluids

from app import constants
from app.constants import CONSTANTS
from app.constants import value as C
from app.engine import coolant_properties, loop_heat_capacity, simulate
from app.models import CduConfig, Environment, Scenario, Workload


def test_the_design_point_figures_are_the_table_at_the_design_temperature():
    assert constants.COOLANT is fluids.DOWFROST_30V
    assert C("coolant_design_c") == 32.0
    assert C("rho_pg25") == fluids.rho(fluids.DOWFROST_30V, 32.0) / 1000.0
    assert C("cp_pg25") == fluids.cp(fluids.DOWFROST_30V, 32.0)
    # Dow's rows at 10 and 40 °C bracket them.
    assert 1.01956 < C("rho_pg25") < 1.03371
    assert 3.821 < C("cp_pg25") < 3.903


def test_both_cite_the_table_and_say_it_is_thirty_percent():
    for name in ("rho_pg25", "cp_pg25"):
        const = CONSTANTS[name]
        assert not const.estimated
        assert "180-01314-1019" in const.source
        assert "30 % propylene glycol" in const.source
        assert "PG25" in const.source and "no table was opened" in const.source


def test_constants_py_types_neither_figure():
    source = open(constants.__file__, encoding="utf-8").read()
    assert "value=1.04" not in source and "value=3.8," not in source
    assert "COOLANT_ESTIMATE" not in source


def test_the_engine_reads_the_table_at_the_coolant_temperature():
    for t in (15.0, 20.0, 32.0, 47.5, 65.0, 90.0):
        rho, cp = coolant_properties(t)
        assert rho == pytest.approx(fluids.rho(fluids.DOWFROST_30V, t) / 1000.0, rel=1e-12)
        assert cp == pytest.approx(fluids.cp(fluids.DOWFROST_30V, t), rel=1e-12)
    # Exactly the constants at the design temperature.
    assert coolant_properties(32.0) == (C("rho_pg25"), C("cp_pg25"))
    # Warmer coolant: lighter, and holds more heat per kilogram.
    assert coolant_properties(60.0)[0] < coolant_properties(20.0)[0]
    assert coolant_properties(60.0)[1] > coolant_properties(20.0)[1]


def test_the_table_range_is_guarded_not_extrapolated():
    """The supply never leaves 15 to 95 °C; outside the table's 10 to
    120 °C the engine holds the end row rather than raise mid-run."""
    assert coolant_properties(5.0) == coolant_properties(10.0)
    assert coolant_properties(130.0) == coolant_properties(120.0)


def test_per_litre_the_move_is_under_one_percent_over_the_twins_range():
    """What every loop rise depends on is ρ·cp. The old 3.952 kJ/(L·K) is
    0.1 % under the table at 15 °C and 0.9 % under it at 60 °C."""
    old = 1.04 * 3.8
    for t in (15.0, 20.0, 32.0, 40.0, 60.0, 85.0):
        rho, cp = coolant_properties(t)
        assert 0.0 < rho * cp / old - 1.0 < 0.01, t


def test_the_loop_heat_capacity_follows_the_coolant():
    """200 L of coolant and the 40 kg plate pack: 814.7 kJ/K at the 32 °C
    design temperature (was 810.4), a little more when warm."""
    assert loop_heat_capacity(32.0) == pytest.approx(814.66, abs=0.01)
    assert loop_heat_capacity(20.0) == pytest.approx(812.34, abs=0.01)
    assert loop_heat_capacity(60.0) > loop_heat_capacity(32.0)


def test_a_warm_loop_carries_the_same_heat_on_a_smaller_rise():
    """Per tick, not once: the same 200 kW at 340 L/min rises 8.91 K over a
    32 °C supply and 8.88 K over a 45 °C one, because ρ·cp is larger warm."""
    cool = simulate(Scenario(workload=Workload(util_pct=100), duration_s=600))[0][-1]
    warm = simulate(Scenario(
        config=CduConfig(min_supply_c=45),
        workload=Workload(util_pct=100), duration_s=600))[0][-1]
    assert cool.it_load_kw == warm.it_load_kw == 200.0
    assert cool.sec_supply_c == 32.0 and warm.sec_supply_c == 45.0
    rise_cool = cool.sec_return_c - cool.sec_supply_c
    rise_warm = warm.sec_return_c - warm.sec_supply_c
    assert rise_warm < rise_cool
    assert rise_cool == pytest.approx(200.0 / (340 / 60 * 3.97331), abs=0.01)


def test_the_supply_the_table_is_read_at_is_the_guarded_one():
    """A dew point above the supply lifts it at once (the condensation
    guard); the properties are read after that lift, at the reported
    supply, so the rack-loop rise matches the reported temperature."""
    s = simulate(Scenario(environment=Environment(dew_point_c=28),
                          config=CduConfig(min_supply_c=15), duration_s=10))[0][0]
    rho, cp = coolant_properties(s.sec_supply_c)
    rise = s.it_load_kw / (s.sec_flow_lpm / 60.0 * rho * cp)
    assert s.sec_return_c - s.sec_supply_c == pytest.approx(rise, abs=0.011)
