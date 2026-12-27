"""The two-node scenarios (TI-072): witness link and node A, in both orders."""

from __future__ import annotations

from itertools import product

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMIES, TWO_NODE_ANATOMY
from app.main import SCENARIOS, app
from app.twonode import (
    NODE_FIRST_ID,
    NODE_FIRST_PHASES,
    PHASE_ORDER,
    TWO_NODE_ID,
    VMS,
    available,
    data_copies,
    simulate_node_first,
    simulate_two_node,
    truth_table,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

client = TestClient(app)

TRACES = {
    TWO_NODE_ID: (simulate_two_node, PHASE_ORDER),
    NODE_FIRST_ID: (simulate_node_first, NODE_FIRST_PHASES),
}


@pytest.mark.parametrize("node_a,node_b,witness", list(product((True, False), repeat=3)))
def test_available_is_two_votes_and_a_copy(node_a, node_b, witness):
    expected = sum((node_a, node_b, witness)) >= 2 and (node_a or node_b)
    assert available(node_a, node_b, witness) is bool(expected)


def test_the_truth_table_has_all_eight_states_from_the_same_function():
    rows = truth_table()
    assert len({(r["nodeA"], r["nodeB"], r["witness"]) for r in rows}) == 8
    for r in rows:
        assert r["available"] is available(r["nodeA"], r["nodeB"], r["witness"])
    assert sum(r["available"] for r in rows) == 4
    assert client.get("/api/twonode").json()["rows"] == rows


@pytest.mark.parametrize("scenario", list(TRACES))
def test_trace_invariants(scenario):
    simulate, phases = TRACES[scenario]
    assert_trace_invariants(simulate(), TraceProfile(phases=phases, anatomy=TWO_NODE_ANATOMY))
    assert_deterministic(simulate)
    assert ANATOMIES[scenario] is TWO_NODE_ANATOMY


def test_the_engine_is_pure():
    import app.twonode

    assert_engine_is_pure(app.twonode)


def test_witness_loss_alone_stops_nothing():
    healthy, lost = simulate_two_node()[:2]
    assert lost.phase == "witness-lost"
    assert lost.vms_running == healthy.vms_running == VMS
    assert (lost.votes_reachable, lost.votes_needed) == (2, 2)


def test_a_node_lost_with_the_witness_unreachable_stops_every_vm():
    step = next(s for s in simulate_two_node() if s.phase == "node-lost")
    assert step.vms_running == 0
    assert step.data_copies_healthy == 1
    assert (step.votes_reachable, step.votes_needed) == (1, 2)


def test_the_vms_return_when_the_link_does_with_node_a_still_down():
    by_phase = {s.phase: s for s in simulate_two_node()}
    assert by_phase["restart"].vms_running == VMS
    assert "storage-n1" in by_phase["restart"].failed_regions


def test_the_other_order_keeps_every_vm_running():
    """vSAN recounts after a node failure, so the same second fault is survived."""
    by_phase = {s.phase: s for s in simulate_node_first()}
    assert by_phase["node-lost"].vms_running < VMS
    for phase in ("recount", "witness-lost", "witness-back"):
        assert by_phase[phase].vms_running == VMS, phase
    lost = by_phase["witness-lost"]
    assert lost.votes_reachable >= lost.votes_needed
    # The unadjusted count would have said no: that is what the recount changes.
    assert not available(False, True, False)


@pytest.mark.parametrize("scenario", list(TRACES))
def test_no_data_is_ever_lost(scenario):
    for s in TRACES[scenario][0]():
        assert s.data_copies_healthy >= 1, s.label
        assert data_copies("storage-n1" not in s.failed_regions, True) >= s.data_copies_healthy
        assert (s.vms_running > 0) <= (s.votes_reachable >= s.votes_needed), s.label


@pytest.mark.parametrize("scenario", list(TRACES))
def test_the_route_serves_the_trace_at_every_level(scenario):
    for level in (1, 3, 5):
        body = client.get("/api/firstrun", params={"scenario": scenario, "level": level}).json()
        assert_viz(body)
        assert len(body["trace"]) == 7
        anatomy = client.get("/api/anatomy", params={"scenario": scenario, "level": level}).json()
        assert anatomy["id"] == "vxrail-two-node"
    assert scenario in [s.id for s in SCENARIOS]


def test_the_two_node_map_fits_and_the_first_run_is_untouched():
    for r in TWO_NODE_ANATOMY.regions:
        assert r.x >= 0 and r.x + r.w <= TWO_NODE_ANATOMY.width, r.id
        assert r.y >= 0 and r.y + r.h <= TWO_NODE_ANATOMY.height, r.id
    first = client.get("/api/firstrun").json()["trace"]
    assert not any("votesReachable" in s for s in first)
