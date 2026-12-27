"""The power cap (TI-104): a cap on wall watts met by slowing processors and
GPUs, while fans, drives and memory take what they take.

The item's acceptance checks as tests, plus the identities under any cap.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

from app.constants import value as C
from app.engine import simulate
from app.labs import measure
from app.main import app
from app.models import (
    CappedSimState,
    CappedSpareAisleSimState,
    CappedSpareSimState,
    Environment,
    Scenario,
    ServerConfig,
    SimEvent,
    SimState,
    Workload,
)
from app.presets import AI_TRAINING, BALANCED, GPU_NODE, GUIDED_SCENARIOS, HPC, MAX_CPU
from app.validation import validate
from twinkit.proptest import property_settings

GUIDED = {g.id: g.scenario for g in GUIDED_SCENARIOS}
CONTROLLERS = ("integral", "pi", "pi-fixed")


def _run(cap=None, *, inlet=22.0, cfg=MAX_CPU, wl=HPC, duration=900, events=()):
    return simulate(Scenario(
        config=cfg, workload=wl, environment=Environment(inlet_c=inlet),
        duration_s=duration, power_cap_w=cap, events=list(events),
    ))


def test_no_cap_keeps_the_old_state_and_the_old_wire():
    trace, _, _ = _run(duration=60)
    assert all(type(s) is SimState for s in trace)
    assert "powerCapW" not in Scenario().model_dump(by_alias=True)
    assert "power_cap_w" not in Scenario().model_dump()
    assert Scenario(power_cap_w=900).model_dump(by_alias=True)["powerCapW"] == 900


def test_a_cap_above_the_peak_changes_no_field():
    free, free_log, free_summary = _run()
    cap = free_summary.peak_ac_w + 1
    capped, log, summary = _run(cap)
    assert summary == free_summary and log == free_log
    for a, b in zip(free, capped):
        assert type(b) is CappedSimState
        assert {k: v for k, v in b.model_dump().items() if k in SimState.model_fields} == a.model_dump()
        assert b.cap_clamp_pct == 0 and not b.cap_unmet
        assert b.cap_headroom_w == pytest.approx(cap - b.ac_power_w, abs=0.11)


@pytest.mark.parametrize("controller", CONTROLLERS)
@pytest.mark.parametrize("inlet", [22.0, 27.0, 30.0, 33.0, 35.0])
def test_steady_state_is_under_the_cap_and_does_not_hunt(controller, inlet):
    cfg = MAX_CPU.model_copy(update={"fan_controller": controller})
    for cap in (800, 1000, 1190):
        trace, _, _ = _run(cap, inlet=inlet, cfg=cfg, duration=3600)
        tail = trace[-600:]
        assert max(s.ac_power_w for s in tail) <= cap, (cap, controller, inlet)
        assert not any(s.cap_unmet or s.cpu_throttling for s in tail)


def test_a_gpu_build_is_held_under_its_cap_too():
    trace, _, _ = _run(1300, cfg=GPU_NODE, wl=AI_TRAINING, duration=1800)
    assert max(s.ac_power_w for s in trace[-600:]) <= 1300
    assert trace[-1].cap_clamp_pct > 0
    assert trace[-1].gpu_power_w < _run(cfg=GPU_NODE, wl=AI_TRAINING, duration=1800)[0][-1].gpu_power_w


def test_at_one_cap_a_warm_aisle_leaves_the_processors_less():
    cool = _run(1200, inlet=22)[0][-1]
    warm = _run(1200, inlet=35)[0][-1]
    assert warm.cpu_power_w < cool.cpu_power_w
    assert warm.fan_power_w > cool.fan_power_w
    assert max(cool.ac_power_w, warm.ac_power_w) <= 1200


def test_the_cap_never_touches_fans_drives_or_memory():
    """The fan law is the only thing that sets fan speed: every tick's fan
    watts are the cubic of the speed, the other unclamped parts draw what
    they drew, and a cap in a warm room leaves the fans flat out. (A much
    lower cap leaves less heat, so the fan loop itself then asks for less.)"""
    free, _, _ = _run(inlet=35)
    capped, _, _ = _run(1200, inlet=35)
    pmax = C("fan_pmax_gold_w")
    for prev, a, b in zip(capped, free[1:], capped[1:]):
        # A tick's fan watts are those of the speed set on the tick before.
        assert b.fan_power_w == pytest.approx(
            b.alive_fans * pmax * (prev.fan_rpm_pct / 100) ** 3, rel=0.01, abs=0.3)
        assert (b.drive_power_w, b.dimm_power_w, b.io_power_w) == (
            a.drive_power_w, a.dimm_power_w, a.io_power_w)
    assert capped[-1].fan_rpm_pct == free[-1].fan_rpm_pct == 100
    assert capped[-1].cpu_power_w < free[-1].cpu_power_w


def test_a_cap_that_cannot_be_met_says_so_and_by_how_much():
    trace, log, _ = _run(400)
    last = trace[-1]
    assert last.cap_unmet and last.cap_headroom_w < 0
    # Down at idle and no further.
    assert last.cpu_power_w == pytest.approx(2 * C("cpu_idle_fraction") * 350, abs=0.1)
    messages = [e.message for e in log if "cannot be met" in e.message]
    assert len(messages) == 1 and "over the 400 W cap" in messages[0]


def test_an_event_sets_and_removes_the_cap():
    trace, log, _ = _run(events=[
        SimEvent(at_s=200, action="set-power-cap", value=900),
        SimEvent(at_s=500, action="set-power-cap"),
    ])
    assert trace[199].power_cap_w is None and trace[199].cap_headroom_w is None
    assert trace[199].cpu_power_w == 700
    assert trace[499].power_cap_w == 900 and trace[499].ac_power_w <= 900
    assert trace[500].power_cap_w is None and trace[500].cpu_power_w == 700
    assert [e.message for e in log if e.message.startswith("Power cap")][0] == (
        "Power cap set to 900 W at the wall")
    assert any(e.message == "Power cap removed" for e in log)


def test_hot_spare_and_aisle_carry_the_cap_fields():
    cfg = BALANCED.model_copy(update={"psu_mode": "hot-spare"})
    trace, _, _ = _run(500, cfg=cfg, duration=60)
    assert all(type(s) is CappedSpareSimState for s in trace)
    env = Environment(recirculation_mode="aisle", supply_ratio=0.5)
    trace, _, _ = simulate(Scenario(
        config=cfg, workload=HPC, environment=env, duration_s=60, power_cap_w=500))
    assert all(type(s) is CappedSpareAisleSimState for s in trace)


def test_the_hysteresis_is_wider_than_one_step_can_add():
    """One step up adds at most step × the free CPU and GPU watts, at the
    wall. The band must be wider or the clamp could hunt on its own."""
    boost = C("cpu_boost_multiplier")
    most = max(2 * 350 * boost + 2 * C("gpu_dw_tdp"), 2 * 350 * boost + 6 * C("gpu_sw_tdp"))
    assert C("power_cap_step_up") * most / 0.9 < C("power_cap_hysteresis_w")


@given(
    cap=st.floats(100, 2500),
    inlet=st.floats(15, 45),
    cpu=st.integers(0, 100),
    gpu=st.integers(0, 100),
)
@property_settings()
def test_power_and_heat_balance_under_any_cap(cap, inlet, cpu, gpu):
    wl = Workload(cpu_pct=cpu, mem_pct=50, storage_pct=50, gpu_pct=gpu)
    trace, _, _ = _run(cap, inlet=inlet, cfg=GPU_NODE, wl=wl, duration=200)
    free, _, _ = _run(inlet=inlet, cfg=GPU_NODE, wl=wl, duration=200)
    for s, f in zip(trace, free):
        parts = (s.cpu_power_w + s.gpu_power_w + s.dimm_power_w + s.drive_power_w
                 + s.io_power_w + s.platform_power_w + s.fan_power_w)
        assert s.dc_power_w == pytest.approx(parts, abs=0.4)
        if s.powered_on:
            assert s.ac_power_w == pytest.approx(s.dc_power_w / s.psu_efficiency, rel=1e-3)
            assert s.exhaust_c == pytest.approx(
                s.inlet_effective_c + s.air_heat_w / (s.mass_flow_kgps * C("air_cp")), abs=0.05)
        assert 0 <= s.cap_clamp_pct <= 100
    # Never more processor power than the same tick without a cap, unless
    # the cap kept a part cool enough to avoid the thermal clamp.
    if not any(f.cpu_throttling or f.gpu_throttling for f in free):
        assert all(s.cpu_power_w <= f.cpu_power_w and s.gpu_power_w <= f.gpu_power_w
                   for s, f in zip(trace, free) if s.powered_on and f.powered_on)


def test_capped_in_july_matches_its_narration():
    scenario = GUIDED["capped-in-july"]
    trace, _, summary = simulate(scenario)
    before, after = trace[299], trace[-1]
    assert (round(before.ac_power_w), round(before.fan_power_w), round(before.cpu_power_w)) == (1166, 56, 679)
    assert (round(after.ac_power_w), round(after.fan_power_w), round(after.cpu_power_w)) == (1176, 150, 595)
    free, _, _ = simulate(scenario.model_copy(update={"power_cap_w": None}))
    assert (round(free[-1].ac_power_w), free[-1].cpu_power_w) == (1286, 700)
    assert summary.throttle_seconds == 0


def test_a_lab_counts_capped_watts_as_work_not_done():
    base = Scenario(config=BALANCED, workload=HPC, duration_s=300)
    capped = base.model_copy(update={"power_cap_w": 500.0})
    work = []
    for scenario in (base, capped):
        trace, _, summary = simulate(scenario)
        work.append(measure(scenario, trace, summary, validate(scenario)))
    key = next(k for k in work[0] if "work" in k.lower())
    assert work[1][key] < work[0][key]


def test_the_api_serves_the_cap_fields():
    body = {"powerCapW": 900, "config": MAX_CPU.model_dump(by_alias=True),
            "workload": HPC.model_dump(by_alias=True), "durationS": 60}
    tick = TestClient(app).post("/api/simulate", json=body).json()["trace"][-1]
    assert {"powerCapW", "capClampPct", "capHeadroomW", "capUnmet"} <= set(tick)
    assert TestClient(app).post("/api/simulate", json={"powerCapW": 5}).status_code == 422
