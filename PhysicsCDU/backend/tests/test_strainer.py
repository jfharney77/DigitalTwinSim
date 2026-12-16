"""TI-045: the CDU's strainer as its own series element, and the three faults
that can be told apart by which gauges move."""

from __future__ import annotations

import pytest

from app.constants import MANIFOLD_CONSTANTS, STRAINER_CONSTANTS
from app.engine import simulate
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from app.strainer import drops, flow_factor
from app.validation import validate

FLOW0 = 340.0


def run(events=(), strainer={}, duration=600, **kw):  # noqa: B006
    body = {"events": list(events), "durationS": duration, **kw}
    if strainer is not None:
        body["strainer"] = strainer
    return simulate(Scenario.model_validate(body))


def clog(at, m):
    return {"atS": at, "action": "set-strainer", "value": m}


def test_clean_drops_sum_to_the_cdu_internal_drop():
    s, hx, _ = drops(FLOW0, 1.0, 5)
    assert (s, hx) == (10.0, 50.0)
    assert s + hx == MANIFOLD_CONSTANTS["manifold_feed_dp_kpa"].value == 60
    trace, _, _ = run(duration=30)
    assert (trace[-1].strainer_dp_kpa, trace[-1].hx_dp_kpa,
            trace[-1].pump_head_kpa) == (10.0, 50.0, 124.22)


@pytest.mark.parametrize("m", [1, 2, 8, 20])
@pytest.mark.parametrize("flow", [50.0, 210.0, 340.0, 400.0])
def test_drop_over_flow_squared_depends_only_on_the_multiplier(m, flow):
    s, _, _ = drops(flow, m, 5)
    assert s / flow ** 2 == pytest.approx(m * 10.0 / FLOW0 ** 2, rel=1e-12)


def test_the_trace_keeps_that_law_through_saturation():
    trace, _, _ = run([clog(60, 6), clog(120, 20)], duration=200)
    for s, m in ((trace[30], 1), (trace[90], 6), (trace[-1], 20)):
        assert s.strainer_dp_kpa / s.sec_flow_lpm ** 2 == pytest.approx(
            m * 10.0 / FLOW0 ** 2, rel=1e-3)


def test_below_saturation_flow_holds_while_the_pumps_speed_up():
    trace, _, _ = run([clog(60 * i, m) for i, m in enumerate((2, 4, 6, 8), 1)])
    speeds = [trace[t].pump_speed_pct for t in (30, 90, 150, 210, 270)]
    assert speeds == sorted(speeds) and len(set(speeds)) == 5
    for s in trace:
        assert abs(s.sec_flow_lpm / FLOW0 - 1.0) < 0.01
        assert s.approach_c == pytest.approx(trace[0].approach_c, abs=0.01)


def test_saturated_pumps_lose_flow_and_say_so_once():
    trace, log, _ = run([clog(60, 14)])
    assert trace[-1].pump_speed_pct == 100.0
    assert trace[-1].sec_flow_lpm < 0.99 * FLOW0
    assert sum("can no longer be held" in e.message for e in log) == 1
    assert sum("due for service" in e.message for e in log) == 1
    assert flow_factor(1.0, 3, 5) == 1.0


def _moved(events, **kw):
    """The gauges that differ by more than 1% between the last tick before
    the fault and the end of the run."""
    trace, _, _ = run(events, **kw)
    a, b = trace[59], trace[-1]
    fields = ("strainer_dp_kpa", "hx_dp_kpa", "pump_head_kpa",
              "pump_speed_pct", "pumps_alive", "fac_valve_pct", "approach_c",
              "sec_flow_lpm")
    return {f for f in fields
            if abs(getattr(b, f) - getattr(a, f))
            > 0.01 * max(abs(getattr(a, f)), 1e-9)}


def test_the_three_faults_move_different_gauges():
    cfg = {"config": {"flowSetpointLpm": 300}}   # one pump down still holds it
    strainer = _moved([clog(60, 8)], **cfg)
    fouling = _moved([{"atS": 60, "action": "set-fouling", "value": 150}], **cfg)
    pump = _moved([{"atS": 60, "action": "fail-pump", "index": 0}], **cfg)
    assert strainer == {"strainer_dp_kpa", "pump_head_kpa", "pump_speed_pct"}
    assert fouling == {"fac_valve_pct"}
    assert pump == {"pump_speed_pct", "pumps_alive"}


def test_fouling_raises_the_approach_once_the_valve_is_wide_open():
    moved = _moved([{"atS": 60, "action": "set-fouling", "value": 150}],
                   environment={"facilitySupplyC": 30})
    assert moved == {"approach_c"}      # already wide open: nothing to open


def test_without_the_strainer_model_the_trace_carries_no_pressure():
    trace, _, _ = run(strainer=None, duration=30)
    dumped = trace[-1].model_dump(by_alias=True)
    assert not {"strainerDpKpa", "hxDpKpa", "pumpHeadKpa"} & set(dumped)
    assert "strainer" not in Scenario().model_dump()


def test_a_clean_strainer_changes_no_other_number():
    off, off_log, _ = run(strainer=None, duration=120)
    on, on_log, _ = run(duration=120)
    drop = {"strainer_dp_kpa", "hx_dp_kpa", "pump_head_kpa"}
    assert [s.model_dump() for s in off] == [
        {k: v for k, v in s.model_dump().items() if k not in drop} for s in on]
    assert off_log == on_log


def test_a_set_strainer_event_turns_the_model_on():
    trace, _, _ = run([clog(10, 3)], strainer=None, duration=30)
    assert trace[0].strainer_dp_kpa == 10.0
    assert trace[-1].strainer_dp_kpa == 30.0


def test_the_pump_curve_closure_takes_the_clog_too():
    kw = {"manifold": {"closure": "curve"}}
    clean, _, _ = run(duration=30, **kw)
    dirty, _, _ = run(duration=30, strainer={"multiplier": 20}, **kw)
    assert dirty[-1].sec_flow_lpm < clean[-1].sec_flow_lpm
    assert dirty[-1].pump_speed_pct == 100.0
    s = dirty[-1]
    assert s.pump_head_kpa == pytest.approx(
        s.strainer_dp_kpa + s.hx_dp_kpa + s.manifold_dp_kpa, abs=0.02)


def test_the_service_rule_fires_when_drop_over_flow_squared_doubles():
    def level(body):
        return {v.rule_id: v.level for v in validate(
            Scenario.model_validate(body))}.get("strainer")
    assert level({}) is None
    assert level({"strainer": {"multiplier": 1.9}}) == "ok"
    assert level({"strainer": {"multiplier": 2}}) == "warning"
    assert level({"events": [clog(5, 4)]}) == "warning"


def test_the_constants_are_labelled_estimates():
    for name, c in STRAINER_CONSTANTS.items():
        assert c.estimated and "estimate" in c.source and c.unit, name


def test_the_hidden_fault_answer_is_read_off_its_own_trace():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "which-fault")
    trace, _, summary = simulate(g.scenario)
    assert [round(trace[t].strainer_dp_kpa) for t in
            (119, 120, 240, 360, 480)] == [10, 20, 40, 60, 80]
    assert trace[120].sec_flow_lpm == 340
    assert (round(trace[0].pump_speed_pct), round(trace[659].pump_speed_pct)) == (79, 94)
    end = trace[-1]
    assert (end.pump_speed_pct, round(end.sec_flow_lpm),
            round(end.strainer_dp_kpa)) == (100.0, 326, 128)
    for s in trace[:660]:
        assert (s.hx_dp_kpa, s.fac_valve_pct) == pytest.approx(
            (50.0, trace[59].fac_valve_pct), abs=0.2)
    assert summary.trips == 0
    # Nothing shown before the reveal names the fault.
    shown = " ".join([g.title, g.question]).lower()
    assert "it is a clogging strainer" not in shown
