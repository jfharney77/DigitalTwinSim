"""The supply at its certificate (DCI-275): the opt-in
``SystemConfig.psu_curve = "certified"``. The default keeps the 94 % full-load
point every earlier trace was built on."""

from __future__ import annotations

import pytest

from app.constants import PSU_CERTIFIED_CURVE, PSU_EFFICIENCY_CURVE
from app.engine import psu_efficiency, simulate, supply_curve
from app.models import Environment, Scenario, SystemConfig, Workload
from app.validation import validate

BUSY = Workload(gpu_pct=100, cpu_pct=100)


def run(**cfg):
    trace, _, _ = simulate(Scenario(
        config=SystemConfig(**cfg), workload=BUSY,
        environment=Environment(inlet_c=22), duration_s=300, warm_start=True))
    return trace


def test_the_default_sends_nothing_new_and_reads_the_earlier_points():
    assert "psuCurve" not in SystemConfig().model_dump(by_alias=True)
    assert SystemConfig(psu_curve="certified").model_dump(by_alias=True)["psuCurve"] == "certified"
    assert supply_curve(SystemConfig()) is PSU_EFFICIENCY_CURVE
    assert supply_curve(SystemConfig(psu_curve="certified")) is PSU_CERTIFIED_CURVE
    assert not any(v.rule_id == "psu-certified" for v in validate(Scenario()))


def test_the_two_curves_part_only_above_half_load():
    for i in range(121):
        x = i / 100
        a, b = psu_efficiency(x), psu_efficiency(x, PSU_CERTIFIED_CURVE)
        assert a == b if x <= 0.5 else a > b


@pytest.mark.parametrize("product, supplies", [("xe7745", 4), ("xe9680", 6)])
def test_only_the_wall_side_moves(product, supplies):
    cfg = dict(product=product, psu_capacity_w=2800, pcie_gpu_tdp_w=600)
    earlier, certified = run(**cfg), run(**cfg, psu_curve="certified")
    for a, b in zip(earlier, certified, strict=True):
        assert a.dc_power_w == b.dc_power_w and a.fan_rpm_pct == b.fan_rpm_pct
        assert b.ac_power_w >= a.ac_power_w
    x = earlier[-1].dc_power_w / (supplies * 2800)
    assert x > 0.5
    assert certified[-1].ac_power_w / earlier[-1].ac_power_w == pytest.approx(
        psu_efficiency(x) / psu_efficiency(x, PSU_CERTIFIED_CURVE), rel=1e-3)


def test_the_liquid_rack_has_shelves_and_ignores_it():
    assert run(product="xe9712") == run(product="xe9712", psu_curve="certified")


def test_the_note_names_both_figures_and_the_source():
    note = next(v for v in validate(Scenario(config=SystemConfig(psu_curve="certified")))
                if v.rule_id == "psu-certified")
    assert note.level == "ok" and "91%" in note.message and "94%" in note.message
    assert "80 PLUS" in note.source
