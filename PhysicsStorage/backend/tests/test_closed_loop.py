"""TI-142: an application that waits for each request before sending the
next. The acceptance criteria of the spec, plus the guided scenario's numbers.
"""

from __future__ import annotations

import pytest

from app.closedloop import closed_form_k, solve_k
from app.constants import value as C
from app.engine import simulate
from app.labs import LABS_BY_ID, REFERENCE_SOLUTIONS, grade_scenario
from app.models import Scenario, SimEvent, Workload
from app.presets import COMMIT_LOG, GUIDED_SCENARIOS, POWERMAX_4, POWERSTORE_2
from app.validation import validate

LOG = next(g for g in GUIDED_SCENARIOS if g.id == "one-thread-commit-log").scenario


def commit_log(n: int = 1, km: int = 100, units: int = 4, events=()) -> Scenario:
    return Scenario(
        config=POWERMAX_4.model_copy(
            update={"srdf": "sync", "distance_km": km, "units": units}),
        workload=COMMIT_LOG.model_copy(update={"outstanding": n}),
        duration_h=12, events=list(events),
    )


def first(scenario: Scenario):
    return simulate(scenario)[0][0]


@pytest.mark.parametrize("n", [1, 7, 64, 1000, 10000])
@pytest.mark.parametrize("capacity_k,service_ms", [(800.0, 0.065), (3600.0, 0.06), (80.0, 8.0)])
def test_the_solver_matches_the_closed_form_with_no_added_delay(n, capacity_k, service_ms):
    solved = solve_k(n, capacity_k, lambda u: service_ms / (1.0 - u))
    assert solved == pytest.approx(closed_form_k(n, capacity_k, service_ms), rel=1e-9)
    assert solved < capacity_k


def test_nothing_outstanding_or_no_ceiling_completes_nothing():
    assert solve_k(0, 800.0, lambda u: 1.0) == 0.0
    assert solve_k(1, 0.0, lambda u: 1.0) == 0.0


def test_one_outstanding_is_one_over_latency():
    far, near = first(commit_log(km=100)), first(commit_log(km=0))
    assert far.latency_ms == pytest.approx(1.065, abs=0.001)
    assert far.iops_delivered_k == pytest.approx(0.939, abs=0.001)   # ~940 a second
    assert near.latency_ms == pytest.approx(0.065, abs=0.001)
    assert near.iops_delivered_k == pytest.approx(15.3, abs=0.1)


@pytest.mark.parametrize("scv", [None, 0.0])
def test_littles_law_on_every_online_tick(scv):
    for n in (1, 64, 10000):
        scenario = commit_log(n=n, events=[
            SimEvent(at_h=2, action="fail-drive"),
            SimEvent(at_h=4, action="add-nodes", value=2),
        ])
        if scv is not None:
            scenario = scenario.model_copy(update={"queue_tail": "pk", "service_scv": scv})
        for s in simulate(scenario)[0]:
            assert s.littles_n == pytest.approx(n, rel=1e-3), s.t_h
            assert s.iops_delivered_k * s.latency_ms == pytest.approx(n, rel=1e-3), s.t_h


def test_doubling_the_array_does_not_help_one_thread():
    four, eight = first(commit_log(units=4)), first(commit_log(units=8))
    assert eight.iops_capacity_k == pytest.approx(2 * four.iops_capacity_k)
    assert eight.iops_delivered_k == pytest.approx(four.iops_delivered_k, rel=0.05)


@pytest.mark.parametrize("n", [1, 100, 2700, 2800, 10000])
def test_delivered_never_passes_capacity(n):
    s = first(Scenario(config=POWERSTORE_2, workload=Workload(outstanding=n), duration_h=6))
    assert 0 < s.iops_delivered_k < s.iops_capacity_k
    assert not s.saturated
    # Past the open-loop clamp the tick says so, and the curve is not clamped.
    assert s.past_clamp == (s.iops_delivered_k / s.iops_capacity_k > C("rho_clamp"))
    assert s.past_clamp == (n > 2744)   # 49 x 800k x 0.07 ms


def test_open_loop_states_and_workloads_carry_no_new_keys():
    assert "outstanding" not in Workload().model_dump(by_alias=True)
    wire = first(Scenario()).model_dump(by_alias=True)
    assert "littlesN" not in wire and "pastClamp" not in wire
    assert Workload(outstanding=3).model_dump(by_alias=True)["outstanding"] == 3


def test_the_guided_scenario_only_n_moves_the_commit_rate():
    trace = simulate(LOG)[0]
    one, many, bigger = trace[0], trace[47], trace[-1]
    assert many.iops_delivered_k == pytest.approx(64 * one.iops_delivered_k, rel=0.01)
    assert bigger.units_online == 2 * many.units_online
    assert bigger.iops_delivered_k == pytest.approx(many.iops_delivered_k, rel=0.01)


def test_a_write_burst_does_nothing_and_the_log_says_so():
    trace, log, _ = simulate(commit_log(events=[SimEvent(at_h=2, action="write-burst", value=5)]))
    assert trace[2].iops_delivered_k == trace[0].iops_delivered_k
    assert any("no effect" in e.message for e in log)


def test_the_demand_rule_stands_aside():
    [rule] = [v for v in validate(commit_log()) if v.rule_id == "capacity"]
    assert "outstanding" in rule.message


@pytest.mark.parametrize("lab_id", ["size-for-the-survivor", "burst-fits-the-pipe"])
def test_closing_the_loop_does_not_absorb_a_burst(lab_id):
    """A burst lab cannot be passed by switching to a loop that ignores bursts."""
    ref = REFERENCE_SOLUTIONS[lab_id]
    assert grade_scenario(lab_id, ref).passed
    dodge = ref.model_copy(update={
        "workload": ref.workload.model_copy(update={"outstanding": 4096}),
    })
    assert lab_id in LABS_BY_ID
    assert not grade_scenario(lab_id, dodge).passed
