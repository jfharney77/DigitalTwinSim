"""The two interconnect failures (TI-060): what the pair does with and without
a working heartbeat."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import scenarios
from app.anatomy import ANATOMY
from app.engine import BONDS, DUAL_HOMED, LEAVES, bonds_down, capacity_percent, simulate
from app.main import app as api
from app.scenarios import (
    SIMULATE,
    SPLIT_BRAIN_ID,
    VLTI_DOWN_ID,
    build_choices,
    leaves_claiming_primary,
    pair_consistent,
    secondary_holds_ports,
    simulate_split_brain,
    simulate_vlti_down,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

client = TestClient(api)

PHASES = {
    VLTI_DOWN_ID: ["traffic", "fault", "detect", "holddown", "recover", "restore", "steady"],
    SPLIT_BRAIN_ID: ["traffic", "fault", "split", "drift", "recover", "restore", "steady"],
}

#: The counters a recovered pair must share with the healthy one.
COUNTERS = (
    "leaves_up", "leaves_forwarding", "primary_leaf", "pair_formed", "leaf_versions",
    "bond_members_up", "bonds_up", "bonds_down", "server_facing_gbps", "uplink_gbps",
    "capacity_percent",
)


def _at(trace, phase):
    return next(s for s in trace if s.phase == phase)


@pytest.mark.parametrize("scenario", sorted(SIMULATE))
def test_trace_invariants(scenario):
    assert_trace_invariants(
        SIMULATE[scenario](), TraceProfile(phases=PHASES[scenario], anatomy=ANATOMY)
    )
    assert_deterministic(SIMULATE[scenario])


def test_the_scenarios_module_is_pure():
    assert_engine_is_pure(scenarios)


def test_interconnect_failure_with_a_heartbeat_holds_the_secondary_down():
    held = _at(simulate_vlti_down(), "holddown")
    assert held.leaves_forwarding == ["leaf-a"]
    assert held.leaves_up == list(LEAVES)
    assert held.bonds_down == 0
    assert held.capacity_percent == 50
    assert held.leaves_claiming_primary == 1
    assert held.primary_leaf == "leaf-a"
    assert held.pair_consistent is True


def test_split_brain_is_green_on_every_light_and_inconsistent():
    for phase in ("split", "drift"):
        state = _at(simulate_split_brain(), phase)
        assert state.leaves_claiming_primary == 2
        assert state.pair_consistent is False
        assert state.bonds_down == 0
        assert state.capacity_percent == 100
        assert state.bond_members_up == 2
        assert not state.vlti_up and not state.heartbeat_up


@pytest.mark.parametrize("scenario", sorted(SIMULATE))
def test_recovery_restores_the_interconnect_first_and_ends_as_it_began(scenario):
    trace = SIMULATE[scenario]()
    lost = next(i for i, s in enumerate(trace) if not s.vlti_up)
    back = next(i for i in range(lost, len(trace)) if trace[i].vlti_up)
    assert trace[back].phase == "recover"
    # The interconnect returns while leaf B's ports are still held.
    assert trace[back].leaves_forwarding == ["leaf-a"]
    assert all(s.vlti_up for s in trace[back:])
    healthy = next(s for s in simulate() if s.phase == "traffic")
    for field in COUNTERS:
        assert getattr(trace[0], field) == getattr(healthy, field), field
        assert getattr(trace[-1], field) == getattr(healthy, field), field
    assert trace[-1].pair_consistent and trace[-1].leaves_claiming_primary == 1


@pytest.mark.parametrize("scenario", sorted(SIMULATE))
def test_every_counter_comes_from_the_pure_functions(scenario):
    for s in SIMULATE[scenario]():
        forwarding = tuple(s.leaves_forwarding)
        assert s.bonds_down == bonds_down(True, forwarding, DUAL_HOMED)
        assert s.capacity_percent == capacity_percent(forwarding)
        assert s.pair_consistent == pair_consistent(s.vlti_up, forwarding)
        assert s.bonds_up == 48 and set(BONDS) <= set(s.active_regions)
        # A failed link is never drawn as doing work.
        assert s.vlti_up or "vlti" not in s.active_regions
        assert s.heartbeat_up or "heartbeat" not in s.active_regions


def test_the_rules_over_both_links():
    assert secondary_holds_ports(False, True)
    assert not secondary_holds_ports(False, False)
    assert not secondary_holds_ports(True, False)
    assert leaves_claiming_primary(False, False) == 2
    assert leaves_claiming_primary(False, True) == leaves_claiming_primary(True, False) == 1


def test_the_build_choice_reads_its_outcomes_from_the_traces():
    separate, shared = build_choices()
    assert (separate.leaves_claiming_primary, separate.capacity_percent, separate.pair_consistent) == (1, 50, True)
    assert (shared.leaves_claiming_primary, shared.capacity_percent, shared.pair_consistent) == (2, 100, False)
    assert separate.bonds_down == shared.bonds_down == 0


def test_the_default_trace_carries_none_of_the_new_fields():
    default = client.get("/api/pair").json()
    assert default == client.get("/api/pair?scenario=upgrade").json()
    for step in default["trace"]:
        assert not {"vltiUp", "heartbeatUp", "pairConsistent", "leavesClaimingPrimary"} & set(step)


@pytest.mark.parametrize("scenario", sorted(SIMULATE))
@pytest.mark.parametrize("level", [1, 3, 5])
def test_the_routes(scenario, level):
    body = client.get(f"/api/pair?scenario={scenario}&level={level}").json()
    assert body["scenario"]["id"] == scenario
    assert body["scenario"]["sources"]
    assert len(body["trace"]) == 7
    assert_viz(body, tolerance=0)


def test_the_list_and_the_unknown_id():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == ["upgrade", VLTI_DOWN_ID, SPLIT_BRAIN_ID]
    assert client.get("/api/pair?scenario=nope").status_code == 404
