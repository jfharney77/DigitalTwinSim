"""The supply at its certificate (DCI-275): the opt-in
``ServerConfig.psu_curve = "certified"``. The default keeps the 94 % full-load
point every earlier trace was built on."""

from __future__ import annotations

import pytest

from app.constants import PSU_CERTIFIED_CURVE, PSU_EFFICIENCY_CURVE
from app.engine import psu_efficiency, simulate, supply_curve
from app.models import Environment, Scenario, ServerConfig
from app.presets import CELL_SITE, RAN
from app.validation import validate


def run(cfg):
    trace, _, _ = simulate(Scenario(config=cfg, workload=RAN,
                                    environment=Environment(inlet_c=25),
                                    duration_s=300, warm_start=True))
    return trace


def test_the_default_sends_nothing_new_and_reads_the_earlier_points():
    assert "psuCurve" not in ServerConfig().model_dump(by_alias=True)
    assert ServerConfig(psu_curve="certified").model_dump(by_alias=True)["psuCurve"] == "certified"
    assert supply_curve(ServerConfig()) is PSU_EFFICIENCY_CURVE
    assert supply_curve(ServerConfig(psu_curve="certified")) is PSU_CERTIFIED_CURVE
    assert not any(v.rule_id == "psu-certified" for v in validate(Scenario()))


def test_only_the_wall_side_moves_and_only_above_half_load():
    # One 800 W supply, as the cell-site preset carries, and two 1400 W ones.
    one = CELL_SITE.model_copy(update={"psu_count": 1, "psu_capacity_w": 800, "redundancy": "1+0"})
    two = CELL_SITE.model_copy(update={"psu_count": 2, "psu_capacity_w": 1400, "redundancy": "1+1"})
    for cfg, watts, moves in ((one, 800, True), (two, 2800, False)):
        earlier = run(cfg)
        certified = run(cfg.model_copy(update={"psu_curve": "certified"}))
        for a, b in zip(earlier, certified, strict=True):
            assert a.dc_power_w == b.dc_power_w and a.fan_rpm_pct == b.fan_rpm_pct
        a, b = earlier[-1], certified[-1]
        x = a.dc_power_w / watts
        assert (x > 0.5) is moves
        assert (b.ac_power_w > a.ac_power_w) is moves
        assert b.ac_power_w / a.ac_power_w == pytest.approx(
            psu_efficiency(x) / psu_efficiency(x, PSU_CERTIFIED_CURVE), rel=2e-3)


def test_the_note_names_both_figures_and_the_source():
    note = next(v for v in validate(Scenario(config=ServerConfig(psu_curve="certified")))
                if v.rule_id == "psu-certified")
    assert note.level == "ok" and "91%" in note.message and "94%" in note.message
    assert "80 PLUS" in note.source
