"""DCI-162 (Dell Pro 24 All-in-One) and DCI-212 (Dell Pro Max 18 Plus): the
ledger on every tick, the supply's margin, the two efficiency curves, the
empty-pack rule, and the sources."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import pm18 as pm18_module
from app import pro24 as pro24_module
from app.constants import CONSTANTS, PSU_CLASS_CURVES, PSU_CLASS_SOURCE
from app.engine import psu_efficiency, simulate
from app.main import app
from app.models import DeviceConfig, Environment, Scenario, SimEvent, Workload
from app.presets import (
    AW_LAPTOP,
    CONFIG_PRESETS,
    GUIDED_SCENARIOS,
    PM18_165W,
    PM18_280W,
    PRO24_AIO,
    PRO24_AIO_240,
    STRESS,
)
from app.validation import validate
from twinkit.testing import assert_engine_is_pure

AIO = [PRO24_AIO, PRO24_AIO_240]


def stress(cfg, seconds=600, **env):
    return simulate(Scenario(config=cfg, workload=STRESS, duration_s=seconds,
                             environment=Environment(**env)))


@pytest.mark.parametrize("module", [pm18_module, pro24_module])
def test_fact_modules_are_pure(module):
    assert_engine_is_pure(module)


@pytest.mark.parametrize("module", [pm18_module, pro24_module])
def test_every_fact_names_a_source_and_estimates_say_so(module):
    for name, fact in module.FACTS.items():
        assert fact.source, name
        assert fact.estimated == fact.source.startswith("estimate"), name


def test_presets_carry_the_figures():
    assert (PM18_165W.charger_w, PM18_280W.charger_w, PM18_165W.battery_wh) == (165, 280, 96)
    assert (PM18_165W.cpu_pl1_w, PM18_165W.gpu_tgp_w, PM18_165W.fan_count) == (55, 175, 3)
    assert "StorageReview" in pm18_module.FACTS["gpu_limit_w"].source
    assert (PRO24_AIO.cpu_pl1_w, PRO24_AIO.cpu_pl2_w, PRO24_AIO.psu_capacity_w) == (65, 121, 160)
    assert PRO24_AIO.psu_class == "bronze" and PRO24_AIO_240.psu_class == "platinum"
    blurb = next(p for p in CONFIG_PRESETS if p.id == "pro24-aio-240").blurb
    assert "pairing to confirm" in blurb


# --- All-in-one -----------------------------------------------------------

@pytest.mark.parametrize("cfg", AIO)
def test_aio_ledger_closes_on_every_tick(cfg):
    trace, _, _ = stress(cfg)
    for s in trace:
        dc = s.cpu_power_w + s.base_power_w + s.fan_power_w + s.panel_power_w
        assert dc == pytest.approx(s.system_power_w, abs=0.2), s.t
        assert s.ac_input_w * s.psu_efficiency == pytest.approx(s.system_power_w, abs=0.2), s.t
        assert s.panel_power_w == 15 and s.gpu_power_w == 0 and s.battery_discharge_w == 0


@pytest.mark.parametrize("cfg", AIO)
def test_pl2_then_pl1_with_the_supply_never_over(cfg):
    trace, _, summary = stress(cfg)
    assert [s.cpu_power_w for s in trace[:28]] == [121.0] * 28
    assert {s.cpu_power_w for s in trace[28:]} == {65.0}
    assert all(s.system_power_w <= cfg.psu_capacity_w for s in trace)
    assert summary.throttle_seconds == 0 and not summary.shutdown


def test_the_spec_margins():
    trace, _, _ = stress(PRO24_AIO)
    assert max(s.system_power_w for s in trace) == pytest.approx(151.5, abs=0.5)
    assert trace[-1].system_power_w == pytest.approx(95, abs=2)
    assert pro24_module.burst_dc_w() == 151 and pro24_module.sustained_dc_w() == 95


def test_bronze_draws_more_at_the_wall_for_the_same_work():
    bronze, _, _ = stress(PRO24_AIO)
    platinum, _, _ = stress(PRO24_AIO_240)
    for a, b in zip(bronze, platinum):
        assert a.system_power_w == b.system_power_w, a.t
        assert a.ac_input_w > b.ac_input_w, a.t
    ratio = bronze[-1].ac_input_w / platinum[-1].ac_input_w
    assert 1.05 <= ratio <= 1.12


def test_the_curves_are_the_80_plus_thresholds_and_say_so():
    for name, points in {"bronze": (0.82, 0.85, 0.82), "platinum": (0.90, 0.92, 0.89)}.items():
        assert [e for _, e in PSU_CLASS_CURVES[name]] == list(points)
        assert psu_efficiency(0.05, name) == points[0]
    assert "not measurements" in PSU_CLASS_SOURCE


def test_the_panel_warms_the_cpu():
    with_panel, _, _ = stress(PRO24_AIO)
    without, _, _ = stress(PRO24_AIO.model_copy(update={"panel_w": 0}))
    assert with_panel[10].cpu_temp_c > without[10].cpu_temp_c


def test_supply_pairing_and_form_factor_rules():
    def levels(cfg):
        return {v.rule_id: v.level for v in validate(Scenario(config=cfg))}
    assert "psu-pairing" not in levels(PRO24_AIO)
    assert levels(PRO24_AIO_240)["psu-pairing"] == "warning"
    assert levels(DeviceConfig(product="alienware", form_factor="aio"))["form-factor"] == "error"
    assert levels(DeviceConfig(product="pro", form_factor="laptop"))["form-factor"] == "error"


# --- Empty-pack rule ------------------------------------------------------

def test_the_165_w_machine_drains_then_is_capped_at_the_adapter():
    trace, log, summary = stress(PM18_165W, 5400)
    start = next(s.t for s in trace if s.battery_pct <= 2)
    assert start == pytest.approx(4670, rel=0.01)
    assert all(s.battery_discharge_w > 0 for s in trace[:start])
    for s in trace[start + 1:]:
        assert s.battery_discharge_w == 0 and s.system_power_w <= 165, s.t
    assert trace[-1].pl_state == "adapter-limited"
    assert summary.min_battery_pct == pytest.approx(2.0, abs=0.05) and not summary.shutdown
    assert sum("cut to fit the 165 W adapter" in e.message for e in log) == 1
    # CPU and GPU are scaled together.
    last = trace[-1]
    assert last.gpu_power_w == pytest.approx(106, abs=2)
    assert last.cpu_power_w == pytest.approx(33, abs=1)


def test_the_280_w_machine_never_drains():
    trace, _, summary = stress(PM18_280W, 5400)
    assert summary.min_battery_pct == 100
    assert all(s.battery_discharge_w == 0 and s.pl_state != "adapter-limited" for s in trace)


def test_unplugged_is_unchanged_by_the_rule():
    trace, _, summary = stress(PM18_165W, 5400, plugged_in=False)
    assert next(s.t for s in trace if not s.powered_on) == 1316
    assert summary.shutdown_reason == "battery exhausted"


def test_with_two_fans_the_specs_figures_reproduce():
    """DCI-212 quotes 1,282 s unplugged and 4,395 s to empty; those are the
    two-fan run. With the third fan it also asks for, both move."""
    two = PM18_165W.model_copy(update={"fan_count": None})
    trace, _, _ = stress(two, 5400, plugged_in=False)
    assert next(s.t for s in trace if not s.powered_on) == 1282
    trace, _, _ = stress(two, 5400)
    assert next(s.t for s in trace if s.battery_pct <= 2) == pytest.approx(4304, rel=0.01)


def test_no_step_draws_from_an_empty_pack():
    for cfg in (PM18_165W, AW_LAPTOP.model_copy(update={"charger_w": 130})):
        trace, _, _ = stress(cfg, 14400, start_charge_pct=1)
        assert all(s.battery_pct > 0 for s in trace)
        assert all(s.battery_discharge_w == 0 for s in trace)


def test_an_adapter_that_cannot_carry_the_platform_powers_off():
    s = Scenario(config=PM18_165W, workload=STRESS, duration_s=30,
                 environment=Environment(start_charge_pct=2),
                 events=[SimEvent(at_s=5, action="set-charger", value=10)])
    trace, _, summary = simulate(s)
    assert summary.shutdown and not trace[-1].powered_on


# --- Scenarios, routes, reading battery hours -----------------------------

def test_guided_scenarios():
    by = {g.id: g for g in GUIDED_SCENARIOS}
    assert by["label-says-65w"].compare_preset_id == "pro24-aio-240"
    box = by["adapter-in-the-box"]
    assert box.scenario.config == PM18_165W and box.compare_preset_id == "promax18-280"
    assert box.scenario.duration_s == 5400
    # The narration's figures for the 165 W run.
    trace, _, _ = simulate(box.scenario)
    drain = [s.battery_discharge_w for s in trace if s.battery_discharge_w > 0]
    assert sum(drain) / len(drain) == pytest.approx(67, abs=1)
    start = next(s.t for s in trace if s.battery_pct <= 2)
    assert 77 < start / 60 < 78
    assert all(200 <= s.system_power_w <= 270 for s in trace[:start])


def test_routes_serve_the_sources_and_the_battery_reading():
    client = TestClient(app)
    body = client.get("/api/pm18").json()
    assert body["batteryTestAverageW"] == 26.3
    assert body["facts"]["adapterRequiredDiscreteW"]["value"] == 280
    assert client.get("/api/pro24").json()["facts"]["psuW"]["value"] == 160
    explains = {e["id"] for e in client.get("/api/explain").json()}
    assert "battery-test-reading" in explains
    assert client.get("/api/anatomy?view=aio").json()["id"] == "aio"


def test_older_bodies_do_not_grow_new_fields():
    dumped = AW_LAPTOP.model_dump(by_alias=True)
    assert not {"panelW", "psuClass", "cpuPl2W", "fanCount"} & set(dumped)
    trace, _, _ = stress(AW_LAPTOP, 30)
    assert "panelPowerW" not in trace[0].model_dump(by_alias=True)
