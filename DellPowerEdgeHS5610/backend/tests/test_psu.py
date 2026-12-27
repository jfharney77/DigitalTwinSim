"""The psu-fails scenario (TI-094): three ways to replace a rear power supply."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants
from twinkit.viz import assert_viz

from app.anatomy import ANATOMY
from app.engine import POLICIES, policy_costs, simulate
from app.leveling import registry
from app.main import app as api
from app.scenarios import PSU_INTRO

PROFILE = TraceProfile(phases=["running", "service", "restored"], anatomy=ANATOMY)
KEYS = [key for key, _ in POLICIES]


def _trace():
    return simulate("psu-fails")


def test_trace_invariants():
    assert_trace_invariants(_trace(), PROFILE)
    assert_deterministic(lambda: simulate("psu-fails"))


def test_no_scenario_and_baseline_are_the_dimm_story():
    assert simulate() == simulate(None) == simulate("baseline")
    with pytest.raises(KeyError):
        simulate("fan-fails")


def test_rear_io_and_walk_round_never_power_down_and_enter_once():
    for key in ("rear", "walk"):
        sides = [getattr(s, key) for s in _trace()]
        assert all(b.server_powered and b.server_position == "racked" for b in sides)
        assert sides[-1].hot_aisle_entries == 1
        assert sides[-1].downtime_minutes == 0


def test_stay_in_front_enters_never_and_is_down():
    sides = [s.stay for s in _trace()]
    assert all(b.tech_location != "hot" for b in sides)
    assert sides[-1].hot_aisle_entries == 0
    assert sides[-1].downtime_minutes == 3 + 3 + 4 + 3 + 5


def test_nothing_is_powered_while_slid_out_and_downtime_is_the_outage():
    before = 0.0
    for s in _trace():
        for key in KEYS:
            b = getattr(s, key)
            if b.server_position == "slid-out":
                assert not b.server_powered
        added = s.stay.downtime_minutes - before
        before = s.stay.downtime_minutes
        # minutes accrue while off, and on the step that boots it again
        assert (added > 0) == (not s.stay.server_powered or s.label == "Powered on again from the front")


def test_counts_never_fall_and_cords_are_two_per_supply_swap():
    trace = _trace()
    for a, b in zip(trace, trace[1:]):
        for key in KEYS:
            x, y = getattr(a, key), getattr(b, key)
            assert y.hot_aisle_entries >= x.hot_aisle_entries
            assert y.downtime_minutes >= x.downtime_minutes
    assert [getattr(trace[-1], k).power_cords_touched for k in KEYS] == [2, 2, 2]


def test_planner_costs_come_from_the_two_stories():
    costs = {p.id: p for p in policy_costs()}
    end = _trace()[-1]
    for key in KEYS:
        assert costs[key].psu_entries == getattr(end, key).hot_aisle_entries
        assert costs[key].psu_downtime_minutes == getattr(end, key).downtime_minutes
    dimm = simulate()
    service = [s for s in dimm if s.phase in ("service", "restored")]
    assert costs["rear"].dimm_entries == sum(1 for s in service if s.rear.tech_location == "hot") == 2
    assert costs["walk"].dimm_entries == costs["stay"].dimm_entries == 0


def test_with_no_psu_faults_the_cold_aisle_build_is_never_worse():
    costs = {p.id: p for p in policy_costs()}
    for key in ("walk", "stay"):
        assert costs[key].dimm_entries <= costs["rear"].dimm_entries
        assert costs[key].dimm_downtime_minutes <= costs["rear"].dimm_downtime_minutes


def test_routes():
    client = TestClient(api)
    assert client.get("/api/service").json() == client.get("/api/service?scenario=baseline").json()
    assert "policies" not in client.get("/api/service").json()
    body = client.get("/api/service?scenario=psu-fails").json()
    assert body["scenario"] == "psu-fails"
    assert [p["id"] for p in body["policies"]] == KEYS
    assert "downtimeMinutes" in body["trace"][-1]["stay"]
    assert_viz(body)
    assert client.get("/api/service?scenario=nope").status_code == 404
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["baseline", "psu-fails"]


def test_the_new_prose_is_authored_at_all_five_levels():
    trace = _trace()
    for text in [s.description for s in trace] + [PSU_INTRO]:
        assert set(registry()[text]) == {1, 2, 3, 4, 5}, text[:60]
