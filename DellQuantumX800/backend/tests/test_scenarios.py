"""The manager-lost scenarios (TI-064)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import scenarios
from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app as api
from app.scenarios import FLOWS, SCENARIOS, simulate_scenario
from twinkit.testing import assert_engine_is_pure

TRAFFIC_FIELDS = (
    "fabric_tbps", "peak_link_percent", "packets_sent_without_credit",
    "stall_micros_per_sec", "allreduce_gbps", "link_states",
)
STANDBY = "manager-lost"
ALONE = "manager-lost-no-standby"


def by_phase(scenario_id):
    return {s.phase: s for s in simulate_scenario(scenario_id)}


def uses_dead_link(state, route):
    return any(
        route.via == a and b in (route.src, route.dst)
        for a, b in (d.split(">") for d in state.dead_links)
    )


def test_module_is_pure():
    assert_engine_is_pure(scenarios)


@pytest.mark.parametrize("scenario_id", sorted(SCENARIOS))
def test_traces_are_well_formed(scenario_id):
    trace = simulate_scenario(scenario_id)
    assert trace == simulate_scenario(scenario_id)
    assert [s.step for s in trace] == list(range(len(trace)))
    times = [s.elapsed_seconds for s in trace]
    assert times == sorted(set(times))
    ids = {r.id for r in ANATOMY.regions}
    assert all(set(s.active_regions) <= ids for s in trace)
    assert all(s.packets_sent_without_credit == 0 for s in trace)
    for s in trace:
        assert len(s.routes) == FLOWS
        for link in s.link_states:
            assert not link.waiting or link.credit_fill == 0
            if f"{link.a}>{link.b}" in s.dead_links:
                assert link.load_percent == 0 and link.credit_fill == 0


@pytest.mark.parametrize("scenario_id", sorted(SCENARIOS))
def test_the_first_step_is_the_healthy_trace_and_the_death_changes_nothing(scenario_id):
    healthy = simulate()[-1]
    before, died = simulate_scenario(scenario_id)[:2]
    assert died.phase == "sm-lost" and not died.manager_up
    for name in TRAFFIC_FIELDS:
        assert getattr(died, name) == getattr(before, name) == getattr(healthy, name)


def test_a_fabric_with_nothing_wrong_reproduces_the_healthy_ledger():
    base = simulate_scenario(STANDBY)[0]
    numbers = scenarios._fabric(base, dead=False, detour=False, reset=False)
    for name in TRAFFIC_FIELDS:
        if name != "packets_sent_without_credit":
            assert numbers[name] == getattr(simulate()[-1], name), name


@pytest.mark.parametrize("scenario_id", sorted(SCENARIOS))
def test_the_failed_link_strands_flows_until_the_switches_repair_it(scenario_id):
    steps = by_phase(scenario_id)
    down, repair = steps["link-down"], steps["local-repair"]
    assert down.flows_stranded == 3 and down.allreduce_gbps == 0
    assert any(uses_dead_link(down, r) for r in down.routes)
    # Local repair: nothing stranded, no manager, tables unchanged.
    assert repair.flows_stranded == 0 and repair.flows_detoured == 3
    assert not repair.manager_up and repair.routes == down.routes
    # It restores paths, not capacity.
    assert repair.peak_link_percent == 100
    assert 0 < repair.allreduce_gbps < simulate()[-1].allreduce_gbps


@pytest.mark.parametrize("scenario_id", sorted(SCENARIOS))
def test_a_returned_port_is_what_local_repair_cannot_fix(scenario_id):
    waiting = by_phase(scenario_id)["port-waiting"]
    assert waiting.inactive_ports == ["endpoint-e3"]
    assert waiting.flows_stranded == 6 and waiting.allreduce_gbps == 0


def test_after_takeover_no_route_uses_the_dead_link():
    trace = simulate_scenario(STANDBY)
    phases = [s.phase for s in trace]
    assert phases.index("takeover") > phases.index("port-waiting")
    last = trace[-1]
    assert last.phase == "repaired" and last.flows_stranded == 0
    assert last.dead_links and not last.inactive_ports
    assert not any(uses_dead_link(last, r) for r in last.routes)
    sweep = by_phase(STANDBY)["sweep"]
    assert sweep.cycle_cost == max(s.cycle_cost for s in trace)


def test_the_takeover_time_is_the_polling_default():
    steps = by_phase(STANDBY)
    assert steps["takeover"].elapsed_seconds - steps["sm-lost"].elapsed_seconds == 40


def test_without_a_standby_the_job_stays_hung():
    trace = simulate_scenario(ALONE)
    assert not any(s.standby_up for s in trace)
    assert not {"takeover", "sweep", "repaired"} & {s.phase for s in trace}
    last = trace[-1]
    assert last.phase == "stalled"
    assert last.flows_stranded > 0 and last.allreduce_gbps == 0


def test_routes():
    client = TestClient(api)
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == list(SCENARIOS)
    body = client.get(f"/api/fabric?scenario={STANDBY}").json()
    assert body["trace"][2]["flowsStranded"] == 3
    assert body["trace"][2]["deadLinks"] == ["spine-s1>leaf-l2"]
    assert client.get("/api/fabric?scenario=nope").status_code == 404
    assert "flowsStranded" not in client.get("/api/fabric").json()["trace"][0]
    novice = client.get(f"/api/fabric?scenario={STANDBY}&level=1").json()
    assert novice["trace"][1]["description"] != body["trace"][1]["description"]
