"""DCI-090: restore order on one pipe.

The scheduler (``app/restore.py``) is checked against the spec's four-row
table and against brute force; the engine is checked for the three things
that must not move when the estate is split (the wire with no systems, every
other number in the trace, the last completion) and for the one path that
moves the schedule (a corrupt first restore).
"""

from __future__ import annotations

import itertools
import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.constants import value as C
from app.engine import WEIGHTS_NOTE, simulate, simulate_with_plan
from app.leveling import leveled_all
from app.main import app
from app.models import ResilienceConfig, Scenario, SimEvent, System
from app.presets import (
    BLIND,
    CONFIG_PRESETS,
    EXPLAINS,
    GUIDED_SCENARIOS,
    ILLUSTRATIVE_SYSTEMS,
    ORDERED,
    VAULTED,
)
from app.restore import (
    BRUTE_FORCE_MAX,
    POLICIES,
    REMAINDER_ID,
    Job,
    brute_force_best,
    one_block_downtime,
    order_of,
    pipe_hours,
    problems,
    schedule,
    sequence,
    weighted_downtime,
    with_remainder,
)

GBPS = 1.0
DECIDE_H = C("decision_hours")
JOBS = [Job(s.id, s.tb, s.cost_per_h, tuple(s.needs)) for s in ILLUSTRATIVE_SYSTEMS]
IDS = ["identity", "erp", "email", "files", "analytics"]

# The spec's table: hours from the restore order (6 h deciding included)
# for identity, ERP, email, file shares, analytics, then sum(w x C).
TABLE = {
    "largest-first": ([6.6, 61.6, 56.0, 34.3, 47.7], 3240),
    "shared": ([6.6, 28.8, 37.1, 61.6, 47.1], 1848),
    "as-planned": ([6.6, 12.1, 20.4, 48.2, 61.6], 976),
}


def ordered_scenario(policy: str = "as-planned") -> Scenario:
    g = next(g for g in GUIDED_SCENARIOS if g.id == "ordered-recovery")
    return g.scenario.model_copy(update={
        "config": g.scenario.config.model_copy(update={"restore_order": policy}),
    })


def with_systems(config: ResilienceConfig, **more) -> ResilienceConfig:
    return ResilienceConfig(**{**config.model_dump(), "systems": ILLUSTRATIVE_SYSTEMS, **more})


# --- The scheduler ------------------------------------------------------------

@pytest.mark.parametrize("policy", POLICIES)
def test_the_table_is_reproduced_to_one_decimal(policy):
    hours, cost = TABLE[policy]
    slots = {s.id: s for s in schedule(JOBS, GBPS, policy)}
    assert [round(DECIDE_H + slots[i].back_at_h, 1) for i in IDS] == hours
    assert round(weighted_downtime(JOBS, list(slots.values()), DECIDE_H)) == cost


def test_one_block_is_todays_restore():
    total_h = sum(pipe_hours(j.tb, GBPS) for j in JOBS)
    assert round(DECIDE_H + total_h, 1) == 61.6
    assert round(one_block_downtime(JOBS, GBPS, DECIDE_H)) == 3693
    # And it is the engine's own one-block arithmetic.
    assert total_h == pytest.approx(VAULTED.estate_tb * 1000.0 / (GBPS * 3600.0))


def test_the_planned_order_costs_about_a_quarter_of_one_block():
    planned = weighted_downtime(JOBS, schedule(JOBS, GBPS, "as-planned"), DECIDE_H)
    block = one_block_downtime(JOBS, GBPS, DECIDE_H)
    shared = weighted_downtime(JOBS, schedule(JOBS, GBPS, "shared"), DECIDE_H)
    assert planned / block == pytest.approx(0.264, abs=0.001)
    assert shared / planned == pytest.approx(1.89, abs=0.01)


@pytest.mark.parametrize("gbps", [0.5, 1.0, 4.0])
def test_the_last_completion_is_the_same_under_every_policy(gbps):
    total_h = sum(pipe_hours(j.tb, gbps) for j in JOBS)
    for policy in POLICIES:
        last = max(s.back_at_h for s in schedule(JOBS, gbps, policy))
        assert last == pytest.approx(total_h, abs=1e-9), policy


def test_brute_force_agrees_with_the_planned_order_on_the_preset():
    planned = schedule(JOBS, GBPS, "as-planned")
    cost = weighted_downtime(JOBS, planned, DECIDE_H)
    best_cost, best_order = brute_force_best(JOBS, GBPS, DECIDE_H)
    assert round(best_cost, 1) == round(cost, 1) == 976.1
    assert best_order == order_of(planned) == ["identity", "erp", "email", "files", "analytics"]
    # The same answer from the 24 orders spelled out, with no pruning.
    costs = [
        weighted_downtime(JOBS, sequence(JOBS, GBPS, ["identity", *rest]), DECIDE_H)
        for rest in itertools.permutations(IDS[1:])
    ]
    assert len(costs) == 24 and min(costs) == pytest.approx(cost)


def test_no_adjacent_swap_lowers_the_cost_of_the_planned_order():
    """The exchange argument, run: swap any two neighbours the dependencies
    allow to be swapped and the bill never falls."""
    order = order_of(schedule(JOBS, GBPS, "as-planned"))
    cost = weighted_downtime(JOBS, sequence(JOBS, GBPS, order), DECIDE_H)
    needs = {j.id: set(j.needs) for j in JOBS}
    swaps = 0
    for i in range(len(order) - 1):
        a, b = order[i], order[i + 1]
        if a in needs[b]:
            continue
        swapped = order[:i] + [b, a] + order[i + 2:]
        swaps += 1
        assert weighted_downtime(JOBS, sequence(JOBS, GBPS, swapped), DECIDE_H) >= cost
    assert swaps == 3


def test_sharing_the_pipe_never_beats_the_best_sequence():
    for jobs in (JOBS, [Job("a", 5, 1), Job("b", 50, 3), Job("c", 20, 2)]):
        shared = weighted_downtime(jobs, schedule(jobs, GBPS, "shared"))
        best, _ = brute_force_best(jobs, GBPS)
        assert shared >= best


# A dependency graph on which the greedy rule loses: X looks best per pipe
# hour, but A (worth nothing itself) is what unlocks B.
TRAP = [
    Job("x", 10, 10),
    Job("a", 10, 0),
    Job("b", 10, 100, ("a",)),
]


def test_greedy_can_lose_on_a_general_dependency_graph_and_brute_force_finds_it():
    greedy = schedule(TRAP, GBPS, "as-planned")
    assert order_of(greedy) == ["x", "a", "b"]
    best_cost, best_order = brute_force_best(TRAP, GBPS)
    assert best_order == ["a", "b", "x"]
    assert best_cost < weighted_downtime(TRAP, greedy) - 1


def test_the_plan_says_when_greedy_and_brute_force_differ():
    cfg = ResilienceConfig(
        estate_tb=30,
        systems=[System(id=j.id, name=j.id.upper(), tb=j.tb, cost_per_h=j.cost_per_h,
                        needs=list(j.needs)) for j in TRAP],
    )
    _, _, _, plan = simulate_with_plan(Scenario(config=cfg))
    assert plan.brute_force_checked and plan.greedy_is_optimal is False
    assert plan.best_order == ["a", "b", "x"]
    planned = next(p for p in plan.policies if p.policy == "as-planned")
    assert plan.best_weighted_downtime < planned.weighted_downtime
    # On the shipped preset they agree.
    _, _, _, preset = simulate_with_plan(Scenario(config=ORDERED))
    assert preset.greedy_is_optimal is True
    assert preset.best_weighted_downtime == preset.weighted_downtime == 976.1


def test_above_eight_systems_brute_force_is_not_run_and_the_plan_says_so():
    many = [System(id=f"s{i}", name=f"S{i}", tb=10, cost_per_h=i) for i in range(BRUTE_FORCE_MAX + 1)]
    _, _, _, plan = simulate_with_plan(Scenario(config=ResilienceConfig(estate_tb=90, systems=many)))
    assert plan.brute_force_checked is False
    assert plan.greedy_is_optimal is None and plan.best_weighted_downtime is None
    assert brute_force_best([Job(s.id, s.tb, s.cost_per_h) for s in many], GBPS) is None


def test_sizes_that_do_not_fill_the_estate_leave_a_zero_cost_remainder():
    part = [Job("erp", 20, 40), Job("email", 30, 10)]
    jobs = with_remainder(part, 200)
    assert jobs[-1] == Job(REMAINDER_ID, 150, 0.0, ())
    assert with_remainder(JOBS, 200) == JOBS
    cfg = ResilienceConfig(estate_tb=200, systems=[
        System(id="erp", name="ERP", tb=20, cost_per_h=40),
        System(id="email", name="Email", tb=30, cost_per_h=10),
    ])
    _, _, _, plan = simulate_with_plan(Scenario(config=cfg))
    assert [s.id for s in plan.systems] == ["erp", "email", REMAINDER_ID]
    assert plan.systems[-1].name == "Everything else" and plan.systems[-1].cost_per_h == 0
    assert plan.last_back_at_h == 61.56


@pytest.mark.parametrize("systems,why", [
    ([], "empty"),
    ([("a", 10, []), ("a", 10, [])], "unique"),
    ([("a", 10, ["b"])], "unknown"),
    ([("a", 10, ["a"])], "itself"),
    ([("a", 10, ["b"]), ("b", 10, ["a"])], "cycle"),
    ([("a", 150, []), ("b", 60, [])], "more than"),
    ([(REMAINDER_ID, 10, [])], "reserved"),
])
def test_a_list_that_cannot_be_scheduled_is_refused(systems, why):
    jobs = [Job(i, tb, 1.0, tuple(needs)) for i, tb, needs in systems]
    assert any(why in p for p in problems(jobs, 200)), problems(jobs, 200)
    payload = {"estate_tb": 200, "systems": [
        {"id": i, "name": i, "tb": tb, "cost_per_h": 1, "needs": needs}
        for i, tb, needs in systems
    ]}
    with pytest.raises(ValidationError):
        ResilienceConfig(**payload)


def test_more_than_twelve_systems_is_refused():
    with pytest.raises(ValidationError):
        ResilienceConfig(estate_tb=200, systems=[
            {"id": f"s{i}", "name": f"S{i}", "tb": 1, "cost_per_h": 1} for i in range(13)
        ])


# --- The engine ---------------------------------------------------------------

def test_with_no_systems_the_wire_carries_no_new_key():
    """The golden digests pin the bytes; this names the mechanism."""
    assert "systems" not in VAULTED.model_dump() and "restore_order" not in VAULTED.model_dump()
    assert "restoreOrder" not in VAULTED.model_dump(by_alias=True)
    client = TestClient(app)
    body = client.get("/api/simulate").json()
    assert "restorePlan" not in body
    assert all("recoveredWeightPct" not in s for s in body["trace"])
    assert "systems" not in json.dumps(client.get("/api/labs").json())
    by_id = {p["id"]: p for p in client.get("/api/presets/configs").json()}
    assert "systems" not in by_id["vaulted"]["config"]
    assert len(by_id["ordered"]["config"]["systems"]) == 5
    assert by_id["ordered"]["config"]["restoreOrder"] == "as-planned"


@pytest.mark.parametrize("policy", POLICIES)
def test_splitting_the_estate_moves_no_other_number(policy):
    """Same pipe, same 62 hours: every field the one-block trace has reads
    the same, and so does the summary."""
    sc = ordered_scenario(policy)
    trace, log, summary, plan = simulate_with_plan(sc)
    block = sc.model_copy(update={"config": VAULTED})
    block_trace, block_log, block_summary = simulate(block)
    drop = {"recovered_weight_pct"}
    assert [s.model_dump(exclude=drop) for s in trace] == [
        s.model_dump(exclude=drop) for s in block_trace
    ]
    assert summary == block_summary and summary.rto_hours == 62
    assert plan.last_back_at_h == 61.56 and plan.ordered_at_h == 120
    # The log gains one line per system and loses none.
    extra = [e for e in log if e not in block_log]
    assert len(extra) == 5 and all(e.message.startswith("Back in service") for e in extra)
    assert [e for e in log if e in block_log] == block_log


@pytest.mark.parametrize("policy", POLICIES)
def test_the_engine_reports_the_table(policy):
    hours, cost = TABLE[policy]
    _, _, _, plan = simulate_with_plan(ordered_scenario(policy))
    back = {s.id: s.back_at_h for s in plan.systems}
    assert [round(back[i], 1) for i in IDS] == hours
    assert round(plan.weighted_downtime) == cost and plan.policy == policy
    # All four rows ride along whichever policy is chosen.
    assert {p.policy: round(p.weighted_downtime) for p in plan.policies} == {
        "one-block": 3693, "largest-first": 3240, "shared": 1848, "as-planned": 976,
    }
    assert plan.policies[0].back_at_h == {i: 61.56 for i in IDS}
    assert plan.total_cost_per_h == 60


def test_the_share_back_steps_up_as_each_system_lands():
    trace, _, _, plan = simulate_with_plan(ordered_scenario())
    at = {s.t_h: s.recovered_weight_pct for s in trace}
    # Ordered at h+120: identity 6.6 h, ERP 12.1 h, email 20.4 h later.
    assert at[119] == at[120] == at[126] == 0
    assert at[127] == 8.3 and at[132] == 8.3
    assert at[133] == 75.0            # 45 of 60 units an hour
    assert at[141] == 91.7
    assert at[169] == 98.3 and at[181] == 98.3
    assert at[182] == 100.0 and at[480] == 100.0
    # The tick a system counts is the first whole hour at or after it lands.
    for s in plan.systems:
        landed = plan.ordered_at_h + s.back_at_h
        first = next(t for t in sorted(at) if t >= landed and at[t] > at[t - 1])
        assert first - landed < 1


def test_a_corrupt_first_restore_runs_the_schedule_again_from_the_penalty_time():
    slow = [
        SimEvent(at_h=200, action="slow-incident", value=20),
        SimEvent(at_h=560, action="contain"),
        SimEvent(at_h=570, action="attempt-restore"),
    ]
    sc = Scenario(config=with_systems(BLIND), duration_h=1080, events=slow)
    trace, log, summary, plan = simulate_with_plan(sc)
    assert summary.failed_restores == 1 and summary.recovery_succeeded
    assert plan.failed_first_attempt and plan.ordered_at_h == 570

    found = next(e.t_h for e in log if "CORRUPT" in e.message)
    # First pass: 6 h deciding + 55.6 h moving, discovered on the next tick.
    assert found == 570 + 62
    restart = found + C("failed_restore_penalty_h") - 570
    assert plan.move_starts_after_h == restart == 70
    slots = {s.id: s for s in schedule(JOBS, GBPS, "as-planned")}
    for s in plan.systems:
        assert s.back_at_h == round(restart + slots[s.id].back_at_h, 2)
    assert plan.last_back_at_h == round(restart + 200 * 1000 / 3600, 2)
    # Every policy is compared from the same restart.
    assert plan.policies[0].weighted_downtime == round(60 * (restart + 200 * 1000 / 3600), 1)
    assert plan.weighted_downtime == round(
        weighted_downtime(JOBS, list(slots.values()), restart), 1)

    # Nothing counts as back while the corrupt copy is being laid down.
    by_t = {s.t_h: s for s in trace}
    assert all(by_t[t].recovered_weight_pct == 0 for t in range(570, 570 + 70))
    first_back = min(e.t_h for e in log if e.message.startswith("Back in service"))
    assert first_back == 570 + 71          # identity, 70.56 h after the order
    assert by_t[first_back].recovered_weight_pct == 8.3
    assert by_t[570 + 77].recovered_weight_pct == 75.0   # ERP at 76.11 h
    done = next(s.t_h for s in trace if s.recovered)
    assert done == 570 + 126 and summary.rto_hours == 126


def test_a_restore_that_never_starts_still_reports_the_planned_order():
    _, _, _, never = simulate_with_plan(Scenario(config=ORDERED, duration_h=48))
    assert never.ordered_at_h == -1 and never.move_starts_after_h == DECIDE_H
    assert never.weighted_downtime == 976.1
    # No intact copy: the restore is refused and nothing comes back.
    cfg = with_systems(VAULTED.model_copy(update={"vault": False}))
    trace, _, summary, plan = simulate_with_plan(Scenario(config=cfg, duration_h=400, events=[
        SimEvent(at_h=100, action="incident", value=500),
        SimEvent(at_h=120, action="attempt-restore"),
    ]))
    assert not summary.recovery_succeeded and plan.ordered_at_h == -1
    assert all(s.recovered_weight_pct == 0 for s in trace)


def test_systems_with_no_cost_at_all_do_not_divide_by_zero():
    free = [System(id="a", name="A", tb=50, cost_per_h=0), System(id="b", name="B", tb=50)]
    sc = ordered_scenario().model_copy(update={
        "config": ResilienceConfig(**{**VAULTED.model_dump(), "systems": free}),
    })
    trace, _, summary, plan = simulate_with_plan(sc)
    assert summary.recovery_succeeded and plan.weighted_downtime == 0
    assert {s.recovered_weight_pct for s in trace} == {0.0, 100.0}


# --- The edge and the teaching layer -------------------------------------------

def test_the_http_edge_serves_the_plan_and_refuses_a_bad_list():
    client = TestClient(app)
    body = ordered_scenario().model_dump(by_alias=True, mode="json")
    r = client.post("/api/simulate", json=body)
    assert r.status_code == 200
    plan = r.json()["restorePlan"]
    assert plan["weightedDowntime"] == 976.1 and plan["greedyIsOptimal"] is True
    assert [s["id"] for s in plan["systems"]] == IDS
    assert all("recoveredWeightPct" in s for s in r.json()["trace"])
    body["config"]["systems"][1]["needs"] = ["nobody"]
    assert client.post("/api/simulate", json=body).status_code == 422


def test_the_split_run_stays_inside_the_trace_budget():
    """One scalar a tick and one plan a run: the guided scenario's answer
    is smaller than the default trace's ceiling by a wide margin."""
    client = TestClient(app)
    r = client.post("/api/simulate", json=ordered_scenario().model_dump(by_alias=True, mode="json"))
    block = client.post("/api/simulate", json=ordered_scenario().model_copy(
        update={"config": VAULTED}).model_dump(by_alias=True, mode="json"))
    assert len(r.content) - len(block.content) < 20_000
    assert len(json.dumps(r.json()["restorePlan"])) < 4_000


def test_weights_are_called_inputs_wherever_they_appear():
    assert "your input" in WEIGHTS_NOTE and "not data" in WEIGHTS_NOTE
    _, log, _, plan = simulate_with_plan(ordered_scenario())
    assert plan.weights_note == WEIGHTS_NOTE
    assert all("you entered" in e.message for e in log if e.message.startswith("Back in service"))
    preset = next(p for p in CONFIG_PRESETS if p.id == "ordered")
    assert "illustrative" in preset.blurb
    for level in (1, 3, 5):
        g = next(g for g in leveled_all(GUIDED_SCENARIOS, level) if g.id == "ordered-recovery")
        assert "inputs" in " ".join(g.narration), level
        e = next(e for e in leveled_all(EXPLAINS, level) if e.id == "restore-order")
        if level < 5:
            assert "inputs" in e.explanation or "you enter" in e.explanation, level
        assert "your cost per hour" in e.inputs


def test_the_guided_scenario_quotes_the_engines_numbers():
    _, _, _, plan = simulate_with_plan(ordered_scenario())
    by = {p.policy: p.weighted_downtime for p in plan.policies}
    back = {s.id: s.back_at_h for s in plan.systems}
    g = next(g for g in GUIDED_SCENARIOS if g.id == "ordered-recovery")
    text = " ".join(g.narration)
    for quoted in (
        f"{by['as-planned']:,.0f}", f"{by['one-block']:,.0f}",
        f"{by['largest-first']:,.0f}", f"{by['shared']:,.0f}",
        f"{back['erp']:.1f} h", f"{back['email']:.1f} h",
        f"{back['files']:.1f} h", f"{back['analytics']:.1f} h",
        "75%", "92%",
    ):
        assert quoted in text, quoted
