"""Aisle mode (DCI-078): recirculation derived from a contained cold aisle's
pressure and flow balance instead of the fixed dial.

The balance itself (uniqueness of the root, the closed forms, the spec's
table) is tested in ``twinkit/tests/test_aisle.py``. Here: that fixed mode is
untouched, that the engine couples the balance to the server the way
``MODEL.md`` says, and that the guided scenario's narration is the trace.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.constants import value as C
from app.engine import (
    aisle_params,
    aisle_stable_speeds,
    aisle_supply_m3s,
    simulate,
)
from app.main import app
from app.models import (
    AISLE_DEFAULTS,
    AisleSimState,
    Environment,
    Scenario,
    SimEvent,
    SimState,
    SpareAisleSimState,
)
from app.presets import BALANCED, CONFIG_PRESETS, GPU_NODE, GUIDED_SCENARIOS, HPC, WORKLOAD_PRESETS
from app.validation import validate
from twinkit.aisle import point

GUIDED = {g.id: g.scenario for g in GUIDED_SCENARIOS}


def _aisle(**kw) -> Environment:
    return Environment(recirculation_mode="aisle", **kw)


# --- fixed mode is what it was ------------------------------------------------

def test_a_default_environment_serializes_without_the_aisle_settings():
    dumped = Environment().model_dump(by_alias=True)
    assert set(dumped) == {"inletC", "altitudeM", "recirculationPct", "blockedIntakePct"}
    full = _aisle().model_dump(by_alias=True)
    assert {"recirculationMode", "rowServers", "supplyRatio", "leakAreaM2"} <= set(full)
    # Reading accepts both forms.
    assert Environment.model_validate(full) == _aisle()


def test_model_defaults_are_the_constants():
    assert AISLE_DEFAULTS["row_servers"] == C("aisle_row_servers")
    assert AISLE_DEFAULTS["supply_ratio"] == C("aisle_supply_ratio")
    assert AISLE_DEFAULTS["leak_area_m2"] == C("aisle_leak_area_m2")
    env = Environment()
    assert (env.row_servers, env.supply_ratio, env.leak_area_m2) == (
        AISLE_DEFAULTS["row_servers"], AISLE_DEFAULTS["supply_ratio"],
        AISLE_DEFAULTS["leak_area_m2"])


@pytest.mark.parametrize("gid", sorted(set(GUIDED) - {"starved-aisle"}))
def test_fixed_mode_emits_plain_states(gid):
    trace, _, _ = simulate(GUIDED[gid])
    assert all(not isinstance(s, AisleSimState) for s in trace)


def test_aisle_settings_do_nothing_in_fixed_mode():
    base = Scenario(config=BALANCED, workload=HPC, duration_s=300)
    moved = base.model_copy(update={"environment": Environment(
        supply_ratio=0.3, leak_area_m2=0.4, row_servers=5)})
    a, _, _ = simulate(base)
    b, _, _ = simulate(moved)
    assert [s.model_dump() for s in a] == [s.model_dump() for s in b]


# --- the acceptance line: enough supply never recirculates ---------------------

@pytest.mark.parametrize("ratio", [1.0, 1.15, 1.3])
def test_supply_at_or_above_the_rows_free_air_flow_never_recirculates(ratio):
    for preset in CONFIG_PRESETS:
        for wl in WORKLOAD_PRESETS:
            for area in (0.0, 0.03, 0.5):
                trace, _, _ = simulate(Scenario(
                    config=preset.config, workload=wl.workload,
                    environment=_aisle(supply_ratio=ratio, leak_area_m2=area),
                    duration_s=200,
                    events=[SimEvent(at_s=50, action="kill-fan", index=1),
                            SimEvent(at_s=100, action="set-blocked-intake", value=40)],
                ))
                assert all(s.recirc_pct == 0 for s in trace), (preset.id, wl.id, area)
                assert all(s.aisle_pressure_pa >= 0 for s in trace)


# --- the coupling ---------------------------------------------------------------

def test_each_tick_breathes_the_aisle_balance_of_the_heat_last_tick_carried():
    scenario = GUIDED["starved-aisle"]
    trace, _, _ = simulate(scenario)
    env = scenario.environment.model_copy(update={"supply_ratio": 0.42})
    for t in (320, 450, 599):
        prev, now = trace[t - 1], trace[t]
        params = aisle_params(scenario.config, env, now.alive_fans, prev.air_heat_w)
        pt = point(params, prev.fan_rpm_pct / 100.0)
        # air_heat_w and rpm are reported rounded to 0.1, so 0.05 K slack.
        assert now.inlet_effective_c == pytest.approx(pt.inlet_c, abs=0.05)
        assert now.recirc_pct == pytest.approx(100 * pt.recirc_frac, abs=0.2)


def test_the_starved_exhaust_depends_only_on_the_supply():
    # T_out = T_s + P / (rho c_p Q_c) once the row has settled, whatever the
    # fans do: the engine's own exhaust equals the closed form.
    scenario = GUIDED["starved-aisle"]
    trace, _, _ = simulate(scenario)
    s = trace[599]
    rho = C("air_density_sl")
    q_c = s.aisle_supply_m3s
    closed = scenario.environment.inlet_c + (
        scenario.environment.row_servers * s.air_heat_w / (rho * C("air_cp") * q_c))
    assert s.exhaust_c == pytest.approx(closed, abs=0.05)


def test_mass_balance_on_every_tick():
    trace, _, _ = simulate(GUIDED["starved-aisle"])
    for s in trace:
        assert s.aisle_server_m3s + s.bypass_m3s - s.recirc_m3s == pytest.approx(
            s.aisle_supply_m3s, abs=2e-4)


def test_the_supply_is_a_fraction_of_the_rows_free_air_fan_flow():
    env = _aisle(supply_ratio=0.5)
    full = 20 * 6 * C("fan_cfm_std") * C("cfm_to_m3s")
    assert aisle_supply_m3s(BALANCED, env) == pytest.approx(0.5 * full)


def test_a_dark_server_breathes_the_supply():
    trace, _, summary = simulate(Scenario(
        config=BALANCED, workload=HPC, environment=_aisle(supply_ratio=0.4),
        duration_s=120, events=[SimEvent(at_s=60, action="kill-psu"),
                                SimEvent(at_s=61, action="kill-psu")]))
    assert summary.shutdown
    dark = [s for s in trace if not s.powered_on]
    assert dark and all(s.inlet_effective_c == 22.0 for s in dark)
    assert all(s.recirc_pct == 0 for s in dark)


def test_the_dial_is_ignored_in_aisle_mode():
    env = _aisle(supply_ratio=0.45, leak_area_m2=0.1)
    a, _, _ = simulate(Scenario(config=BALANCED, workload=HPC, environment=env,
                                duration_s=200))
    b, _, _ = simulate(Scenario(
        config=BALANCED, workload=HPC,
        environment=env.model_copy(update={"recirculation_pct": 60}),
        duration_s=200, events=[SimEvent(at_s=50, action="set-recirculation", value=90)]))
    assert [s.model_dump() for s in a] == [s.model_dump() for s in b]
    rules = {v.rule_id: v.level for v in validate(Scenario(environment=env.model_copy(
        update={"recirculation_pct": 60})))}
    assert rules["aisle"] == "warning"


def test_validation_reports_the_aisle_only_in_aisle_mode():
    assert "aisle" not in {v.rule_id for v in validate(Scenario())}
    assert {v.rule_id: v.level for v in validate(Scenario(environment=_aisle()))}["aisle"] == "ok"


def test_hot_spare_and_the_aisle_together_carry_both_sets_of_fields():
    trace, _, _ = simulate(Scenario(
        config=BALANCED.model_copy(update={"psu_mode": "hot-spare"}),
        workload=HPC, environment=_aisle(supply_ratio=0.45), duration_s=60))
    assert all(isinstance(s, SpareAisleSimState) for s in trace)
    d = trace[-1].model_dump(by_alias=True)
    assert "psuStatus" in d and "aislePressurePa" in d


def test_the_api_serves_the_aisle_fields_only_in_aisle_mode():
    client = TestClient(app)
    fixed = client.post("/api/simulate", json=Scenario(duration_s=20).model_dump(by_alias=True)).json()
    assert "recircPct" not in fixed["trace"][-1]
    body = Scenario(environment=_aisle(supply_ratio=0.3), duration_s=20).model_dump(by_alias=True)
    got = client.post("/api/simulate", json=body).json()
    # The camel-case alias of "_m3s" is "M3S".
    for key in ("aislePressurePa", "recircPct", "recircM3S", "bypassM3S",
                "aisleSupplyM3S", "aisleServerM3S", "aisleBistable"):
        assert key in got["trace"][-1]


# --- the lesson: the guided scenario's narration is the trace -------------------

def test_starved_aisle_narration_numbers():
    trace, log, summary = simulate(GUIDED["starved-aisle"])
    assert summary.throttle_seconds == 0 and not summary.shutdown
    before, step, settled = trace[299], trace[301], trace[599]
    # Pressurised by about 1 Pa with bypass before the step.
    assert round(before.aisle_pressure_pa) == 1 and before.recirc_pct == 0
    assert before.bypass_m3s > 0
    # About 20% recirculation at the old fan speed ...
    assert round(step.recirc_pct) == 20
    # ... and about 35% once the fans have answered, 55% → 73% rpm.
    assert round(before.fan_rpm_pct) == 55 and abs(settled.fan_rpm_pct - 73) < 1
    assert round(settled.recirc_pct) == 34 or round(settled.recirc_pct) == 35
    assert round(settled.inlet_effective_c * 2) / 2 == 29.5
    assert round(before.fan_power_w) == 15 and round(settled.fan_power_w) == 34
    assert settled.fan_power_w / before.fan_power_w == pytest.approx(2.3, abs=0.05)
    # Sealed at t=600: about 14%, −111 Pa, fans pinned at 100% (90 W).
    sealed = trace[899]
    assert round(sealed.recirc_pct) == 14
    assert round(sealed.aisle_pressure_pa) == -111
    assert sealed.fan_rpm_pct == 100 and sealed.fan_power_w == 90
    # Supply back at t=900: the fans fall to the floor.
    assert trace[-1].fan_rpm_pct == C("fan_floor_pct")
    assert trace[-1].recirc_pct == 0
    assert any("Aisle starved" in e.message for e in log)


def test_faster_fans_breathe_more_exhaust_after_the_step():
    trace, _, _ = simulate(GUIDED["starved-aisle"])
    window = trace[301:600]
    # Over the starved spell, a faster fan tick is a more recirculating tick.
    pairs = sorted((s.fan_rpm_pct, s.recirc_pct) for s in window)
    assert pairs[-1][1] > pairs[0][1]
    assert trace[599].recirc_pct > trace[301].recirc_pct


# --- more than one resting speed is reported, not assumed -----------------------

def test_the_starved_aisle_scenario_is_never_bistable():
    trace, _, _ = simulate(GUIDED["starved-aisle"])
    assert not any(s.aisle_bistable for s in trace)


def test_bistability_appears_for_a_gpu_node_in_a_warm_starved_aisle():
    env = _aisle(supply_ratio=0.6, leak_area_m2=0.1, inlet_c=30)
    floor = C("fan_floor_gpu_pct")
    speeds = aisle_stable_speeds(GPU_NODE, env, HPC, 6, 1.0, 1.0, floor)
    assert len(speeds) == 2 and speeds[-1] == 100.0
    trace, log, _ = simulate(Scenario(config=GPU_NODE, workload=HPC,
                                      environment=env, duration_s=600))
    assert any(s.aisle_bistable for s in trace)
    assert any("bistable" in e.message for e in log)
    # This run's warm-up burst carries it to the upper resting point.
    assert trace[-1].fan_rpm_pct == 100.0


def test_a_single_resting_speed_where_the_aisle_is_fed():
    env = _aisle(supply_ratio=0.6, leak_area_m2=0.01)
    assert len(aisle_stable_speeds(BALANCED, env, HPC, 6, 1.0, 1.0,
                                   C("fan_floor_pct"))) == 1


def test_trace_states_are_plain_or_aisle():
    trace, _, _ = simulate(GUIDED["starved-aisle"])
    assert all(type(s) is AisleSimState for s in trace)
    assert issubclass(AisleSimState, SimState)
