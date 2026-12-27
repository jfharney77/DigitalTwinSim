"""Losing one server: ``survive_one``, ``n_plus_one`` and the N+1 policy.

The brute force here tries every assignment, so it only runs on small fleets.
It is what says how far first fit can be trusted: a "placed" answer is always
right, and a "cannot place" answer only means this method found no room."""

from __future__ import annotations

import itertools

from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st

from twinkit.viz import assert_viz

from app.engine import (
    comparison,
    core_limit,
    losses,
    memory_limit,
    n_plus_one,
    outcome,
    packed_placement,
    simulate,
    survive_one,
    watt_limit,
)
from app.main import app as api
from app.models import Fleet, Workload, WorkloadGroup
from app.presets import DEFAULT_SCENARIO, POWER, PROCESSORS, SCENARIOS, scenario_id

SPARE = [sid for sid in SCENARIOS if sid.endswith("--spare")]


def _within_limits(held: list[Workload], scenario) -> bool:
    return (
        sum(w.vcpus for w in held) <= core_limit(scenario)
        and sum(w.memory_gb for w in held) <= memory_limit(scenario)
        and sum(w.accelerators for w in held) <= scenario.accelerator_slots
        and scenario.base_watts + sum(w.watts for w in held) <= watt_limit(scenario)
    )


def _assert_every_loss_replaces(scenario, placement) -> None:
    """Independent of the engine's bookkeeping: rebuild each survivor."""
    for loss in survive_one(scenario, placement):
        assert loss.homeless == [], (scenario.id, loss.server)
        by_name = {w.name: w for held in placement for w in held}
        survivors = {i + 1: list(h) for i, h in enumerate(placement) if i + 1 != loss.server}
        for move in loss.moved:
            survivors[move.to_server].append(by_name[move.name])
        assert all(_within_limits(h, scenario) for h in survivors.values())
        assert sum(map(len, survivors.values())) == len(by_name)


def test_with_a_spare_every_single_loss_places_everything():
    for sid in SPARE:
        scenario = SCENARIOS[sid]
        last = simulate(scenario)[-1]
        assert last.server_count == n_plus_one(scenario), sid
        placement = packed_placement(scenario)
        placement += [[] for _ in range(last.server_count - len(placement))]
        assert [len(h) for h in placement] == [s.workloads for s in last.servers]
        _assert_every_loss_replaces(scenario, placement)
        assert outcome(scenario).homeless_on_worst_loss == 0


def test_one_server_fewer_leaves_a_workload_homeless():
    for sid in SPARE:
        scenario = SCENARIOS[sid]
        placement = packed_placement(scenario)
        if n_plus_one(scenario) > len(placement):
            # One fewer is the packed fleet itself.
            assert any(l.homeless for l in survive_one(scenario, placement)), sid
        else:
            # One fewer cannot even hold the fleet by this method.
            assert len(placement) == n_plus_one(scenario)


def test_the_memory_heavy_answers():
    def row(processor):
        o = outcome(SCENARIOS[scenario_id("memory-heavy", processor, "single-800")])
        return o.server_count, o.servers_for_n_plus_one, o.homeless_on_worst_loss

    assert row("e-core-144")[:2] == (4, 5)
    assert row("p-core-86")[:2] == (3, 4)
    # Worked by hand: server 4 holds 768 GB and nobody else has room.
    lost = survive_one(DEFAULT_SCENARIO, packed_placement(DEFAULT_SCENARIO))
    assert [sum(w.memory_gb for w in l.homeless) for l in lost] == [768, 768, 768, 768]
    # Five and four are the fewest any method could use: the rest of the
    # fleet has to hold everything.
    assert 3 * 1024 < 3840 <= 4 * 1024
    assert 2 * 86 < 240 <= 3 * 86


def test_the_comparison_keeps_the_spare_policy():
    rows = comparison(SCENARIOS[scenario_id("memory-heavy", "e-core-144", "single-800", "n+1")])
    assert all(r.scenario_id.endswith("--spare") for r in rows)
    assert all(r.server_count == r.servers_for_n_plus_one for r in rows)


def test_a_host_reserve_of_zero_changes_nothing_and_more_takes_memory():
    zero = DEFAULT_SCENARIO.model_copy(update={"host_reserve_gb": 0})
    assert simulate(zero) == simulate(DEFAULT_SCENARIO)
    some = DEFAULT_SCENARIO.model_copy(update={"host_reserve_gb": 32})
    last = simulate(some)[-1]
    assert all(s.memory_limit_gb == 992 and s.used_memory_gb <= 992 for s in last.servers)
    # 256 GB databases now go three to a server, not four.
    assert last.server_count > simulate()[-1].server_count


def test_scenarios_without_a_spare_serve_no_new_input_or_step_field():
    body = TestClient(api).get("/api/pack").json()
    assert not {"sparePolicy", "hostReserveGb"} & set(body["scenario"])
    assert all("openedAsSpare" not in step for step in body["trace"])
    assert [l["server"] for l in body["losses"]] == [1, 2, 3, 4]


def test_a_spare_scenario_is_served_and_its_charts_still_add_up():
    sid = scenario_id("memory-heavy", "e-core-144", "single-800", "n+1")
    body = TestClient(api).get(f"/api/pack?scenario={sid}").json()
    assert_viz(body, tolerance=0)
    packed = next(s for s in body["trace"] if s["phase"] == "packed")
    assert packed["serverCount"] == 5 and packed["openedBy"] == packed["servers"][4]["openedBy"] == "spare"
    assert all(not l["homeless"] for l in body["losses"])


# --- Small fleets, against brute force ----------------------------------------


def _can_place(victims, others, scenario) -> bool:
    for choice in itertools.product(range(len(others)), repeat=len(victims)):
        if all(
            _within_limits(others[i] + [w for w, c in zip(victims, choice) if c == i], scenario)
            for i in range(len(others))
        ):
            return True
    return not victims


def _brute_minimum(workloads, scenario) -> int:
    """The fewest servers for which some assignment survives every loss."""
    for n in range(1, len(workloads) + 2):
        for choice in itertools.product(range(n), repeat=len(workloads)):
            servers = [[w for w, c in zip(workloads, choice) if c == i] for i in range(n)]
            if all(_within_limits(s, scenario) for s in servers) and all(
                _can_place(servers[i], servers[:i] + servers[i + 1:], scenario) for i in range(n)
            ):
                return n
    raise AssertionError("an empty spare always works")


GROUPS = st.lists(
    st.tuples(
        st.sampled_from([8, 32, 48, 64, 96]),
        st.sampled_from([64, 256, 384, 512, 768]),
        st.sampled_from([0, 0, 1, 2]),
        st.sampled_from([15, 90, 380]),
    ),
    min_size=1,
    max_size=5,
)


def _scenario(rows, processor, power):
    fleet = Fleet(id="small", name="small", summary="small", groups=[
        WorkloadGroup(kind=f"g{i}", label="g", count=1, vcpus=c, memory_gb=m,
                      accelerators=a, watts=w)
        for i, (c, m, a, w) in enumerate(rows)
    ])
    return DEFAULT_SCENARIO.model_copy(update={
        "fleet": fleet, "processor": PROCESSORS[processor], "power": POWER[power],
    })


@settings(max_examples=60, deadline=None)
@given(GROUPS, st.sampled_from(sorted(PROCESSORS)), st.sampled_from(sorted(POWER)))
def test_first_fit_is_sound_against_brute_force(rows, processor, power):
    scenario = _scenario(rows, processor, power)
    placement = packed_placement(scenario)
    workloads = [w for held in placement for w in held]
    for loss in survive_one(scenario, placement):
        victims = placement[loss.server - 1]
        others = placement[: loss.server - 1] + placement[loss.server:]
        if not loss.homeless:
            assert _can_place(victims, others, scenario)
    if workloads:
        assert _brute_minimum(workloads, scenario) <= n_plus_one(scenario)


@settings(max_examples=100, deadline=None)
@given(GROUPS, st.sampled_from(sorted(PROCESSORS)), st.sampled_from(sorted(POWER)))
def test_n_plus_one_is_never_below_the_packed_count(rows, processor, power):
    scenario = _scenario(rows, processor, power)
    packed = len(packed_placement(scenario))
    assert packed <= n_plus_one(scenario) <= packed + 1
    spare = scenario.model_copy(update={"spare_policy": "n+1"})
    assert n_plus_one(spare) >= simulate(scenario)[-1].server_count
    assert all(not l.homeless for l in losses(spare))
