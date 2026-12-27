"""Dell Pro Max 14 (DCI-157): two presets that differ only in the adapter,
the burst arithmetic the spec pins, and the pm14-burst scenario's identity
and counters on every step."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import pm14 as pm14_module
from app.engine import simulate
from app.main import app
from app.models import Scenario
from app.pm14 import FACTS, arithmetic, counters
from app.presets import CONFIG_PRESETS, GUIDED_SCENARIOS, PM14_100W, PM14_130W, STRESS
from twinkit.testing import assert_engine_is_pure


def test_module_is_pure():
    assert_engine_is_pure(pm14_module)


def test_the_two_presets_differ_only_in_the_adapter():
    by = {p.id: p for p in CONFIG_PRESETS}
    a, b = by["pm14-100w"].config, by["pm14-130w"].config
    da, db = a.model_dump(), b.model_dump()
    assert {k for k in da if da[k] != db[k]} == {"charger_w"}
    assert (a.charger_w, b.charger_w, a.battery_wh) == (100, 130, 72)
    assert by["pm14-100w"].compare_preset_id == "pm14-130w"
    assert by["pm14-130w"].compare_preset_id == "pm14-100w"
    assert FACTS["gpu_min_w"].value <= a.gpu_tgp_w <= FACTS["gpu_max_w"].value


def test_every_figure_names_its_source_and_estimates_say_so():
    for name, f in FACTS.items():
        assert f.source, name
        if f.estimated:
            assert "estimate" in f.source or "Not re-read" in f.source, name
        else:
            assert any(s in f.source for s in ("Intel", "NVIDIA", "dell.com")), name


def test_the_burst_arithmetic():
    a100, a130 = arithmetic(100), arithmetic(130)
    assert a100.burst_w == 205 == 115 + 75 + 15
    assert a100.burst_battery_w == 105 and a130.burst_battery_w == 75
    assert a100.burst_band_w == (65, 105) and a130.burst_band_w == (35, 75)
    assert a100.sustained_w == 110 and a100.sustained_battery_w == 10
    assert a100.sustained_hours_to_empty == pytest.approx(7.2)
    assert a130.sustained_battery_w == 0 and a130.charge_headroom_w == 20


@pytest.mark.parametrize("cfg", [PM14_100W, PM14_130W])
def test_identity_and_counters_on_every_step(cfg):
    trace, _, _ = simulate(Scenario(config=cfg, workload=STRESS, duration_s=180))
    for s in trace:
        c = counters(s, cfg)
        assert abs(c.adapter_w + c.battery_assist_w - (s.system_power_w + s.charge_w)) <= 1.5, s.t
        assert c.adapter_w <= cfg.charger_w + 0.05, s.t
    burst, sustained = counters(trace[10], cfg), counters(trace[-1], cfg)
    assert trace[10].pl_state == "pl2-boost" and trace[-1].pl_state == "pl1"
    if cfg.charger_w == 100:
        assert burst.battery_assist_w == pytest.approx(47.6, abs=0.2)
        assert sustained.battery_assist_w == pytest.approx(13.1, abs=0.2)
        assert sustained.minutes_to_floor is not None and sustained.minutes_to_floor > 240
    else:
        assert burst.battery_assist_w > 0
        assert sustained.battery_assist_w == 0 and sustained.minutes_to_floor is None
        assert trace[-1].charge_w > 0


def test_the_guided_scenario_and_route():
    g = next(s for s in GUIDED_SCENARIOS if s.id == "pm14-burst")
    assert g.scenario.config == PM14_100W and g.compare_preset_id == "pm14-130w"
    body = TestClient(app).get("/api/pm14").json()
    assert body["arithmetic"]["100"]["burstBatteryW"] == 105
    assert body["arithmetic"]["130"]["burstBatteryW"] == 75
    assert body["simulated"]["130"]["sustained"]["batteryAssistW"] == 0
    assert body["facts"]["cpuTurboW"]["value"] == 115
