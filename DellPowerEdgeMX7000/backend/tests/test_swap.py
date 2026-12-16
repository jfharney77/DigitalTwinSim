"""Scenario test-by-swapping: a healthy sled moved to the faulted bay becomes
that slot's server, and the per-slot identity counter cannot see it."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.swap as swap_module
from app.anatomy import ANATOMY
from app.engine import (
    TEST_BY_SWAPPING,
    count_wearing_another_identity,
    factory_identities,
    identity_owner,
    pool_identities,
    simulate,
    volumes_served,
)
from app.leveling import LEVELS, leveled
from app.main import app as api
from app.models import SwapResponse
from app.viz import SWAP_VIZ
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

PHASES = [
    "attached", "fault", "pulled", "borrowed", "moved", "deploy", "fabric",
    "tested", "returned", "redeploy", "restored", "replacing", "steady",
]


def _trace():
    return simulate(TEST_BY_SWAPPING)


def _at(phase):
    return next(s for s in _trace() if s.phase == phase)


def test_trace_invariants_and_purity():
    assert_trace_invariants(_trace(), TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(_trace)
    assert_engine_is_pure(swap_module)


def test_the_default_trace_is_the_replacement():
    assert simulate(None) == simulate()
    assert "workloads_running" not in type(simulate()[0]).model_fields
    with pytest.raises(ValueError):
        simulate("nope")


def test_the_moved_sled_presents_exactly_slot_3s_identities():
    for phase in ("fabric", "tested"):
        s = _at(phase)
        assert s.sled_tags[2] == "MXA1004"
        assert s.slot_identities[2] == pool_identities(3)
        assert s.sleds_wearing_another_identity == 1


def test_no_factory_address_reaches_the_fabric():
    factory = {a for t in ("MXA1004", "MXB2077") for a in factory_identities(t)}
    for s in _trace():
        assert not factory & {a for ids in s.slot_identities for a in ids}


def test_the_old_counter_cannot_see_it():
    trace = _trace()
    assert all(s.identities_changed == 0 for s in trace)
    tested = _at("tested")
    assert tested.workloads_running == 3
    assert tested.volumes_served == [1, 2, 3]


def test_workloads_go_four_three_and_reach_four_only_with_the_replacement():
    counts = [s.workloads_running for s in _trace()]
    assert counts == [4, 3, 3, 2, 2, 2, 2, 3, 2, 2, 3, 3, 4]
    assert [s.sled_tags[2] for s in _trace()][-1] == "MXB2077"


def test_with_bay_4_empty_nothing_of_slot_4_is_on_the_wire():
    empty = [s for s in _trace() if s.slot_states[3] == "empty"]
    assert empty
    for s in empty:
        wire = {a for ids in s.slot_identities for a in ids}
        assert not wire & set(pool_identities(4))
        assert s.identities_reserved == 16
        assert "profile-s4" in s.active_regions


def test_pulling_sled_4_disturbs_a_neighbour():
    assert _at("borrowed").neighbours_disturbed == 1
    assert _at("pulled").neighbours_disturbed == 0


def test_hands_on_actions_and_the_sled_in_hand():
    assert [s.hands_on_actions for s in _trace()] == [
        0, 0, 1, 2, 3, 3, 3, 3, 4, 5, 5, 6, 6
    ]
    for s in _trace():
        if s.sled_in_hand:
            assert s.sled_in_hand not in s.sled_tags


def test_the_counters_count_what_they_are_handed():
    ids = [pool_identities(s) for s in (1, 2, 3, 4)]
    run = ["running"] * 4
    tags = ["a", "b", "c", "d"]
    home = {"a": 1, "b": 2, "c": 3, "d": 4}
    assert volumes_served(run, ids) == [1, 2, 3, 4]
    assert volumes_served(["post", *run[1:]], ids) == [2, 3, 4]
    # Two sleds on one volume are one workload.
    assert volumes_served(run, [ids[0], ids[0], ids[2], ids[3]]) == [1, 3, 4]
    assert identity_owner(factory_identities("x")) is None
    assert identity_owner([]) is None
    assert count_wearing_another_identity(tags, ids, home) == 0
    crossed = [ids[1], ids[0], ids[2], ids[3]]
    assert count_wearing_another_identity(tags, crossed, home) == 2
    assert count_wearing_another_identity(tags, crossed, {}) == 0


def test_routes():
    client = TestClient(api)
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == ["replacement", TEST_BY_SWAPPING]
    default = client.get("/api/replace").json()
    assert client.get("/api/replace?scenario=replacement").json() == default
    body = client.get(f"/api/replace?scenario={TEST_BY_SWAPPING}").json()
    assert body["scenario"] == TEST_BY_SWAPPING
    assert body["trace"][7]["workloadsRunning"] == 3
    assert client.get("/api/replace?scenario=nope").status_code == 404
    assert_viz(body, tolerance=0)
    assert body["viz"] == SWAP_VIZ.model_dump(by_alias=True)


def test_prose_is_authored_at_all_five_levels():
    payloads = {
        level: leveled(SwapResponse(trace=_trace(), scenario="x"), level)
        for level in LEVELS
    }
    for i in range(len(PHASES)):
        texts = [payloads[level].trace[i].description for level in LEVELS]
        assert len(set(texts)) == 5, PHASES[i]
        assert len(texts[0]) > len(texts[4])
