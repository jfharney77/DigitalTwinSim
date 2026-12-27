"""The failure scenario: one in-rack link does not survive transit (TI-081)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.anatomy import CONNECTIONS, INTERNAL, rack_regions
from app.engine import SCHEDULE, connection_ledger, simulate
from app.leveling import LEVELS
from app.main import app as api
from app.scenarios import (
    FAILED_ID,
    HELD_RACK,
    OTHER_RACKS,
    SCENARIO_PHASES,
    clocks,
    held_rack_links,
    trace,
)
from twinkit.testing import assert_deterministic

client = TestClient(api)


def _by_phase():
    return {s.phase: s for s in trace()}


def test_an_empty_remade_list_gives_the_default_counts():
    for phase in ("order", "integrate", "uplinks", "verify", "online"):
        assert connection_ledger(SCHEDULE, phase, remade=[]) == connection_ledger(SCHEDULE, phase)
    assert connection_ledger(SCHEDULE, "online")[1:] == (70, 8, 0)


def test_the_counter_reads_zero_until_reseat_and_one_after():
    states = trace()
    first = next(i for i, s in enumerate(states) if s.phase == "reseat")
    assert [s.in_rack_connections_made_on_site for s in states] == (
        [0] * first + [1] * (len(states) - first)
    )


def test_the_remade_link_is_one_connection_and_one_remake():
    last = trace()[-1]
    assert len(last.made_connections) == len(set(last.made_connections)) == len(CONNECTIONS)
    assert last.made_connections.count(FAILED_ID) == 1
    assert last.remade_connections == [FAILED_ID]
    total = last.connections_made_at_factory + last.connections_made_on_site
    assert total == len(CONNECTIONS) + 1
    assert last.site_connections_remaining == 0


def test_the_failed_link_is_an_internal_one_from_the_maps_list():
    failed = next(c for c in INTERNAL if c.id == FAILED_ID)
    assert failed.source in rack_regions(HELD_RACK)
    assert failed.target in rack_regions(HELD_RACK)
    assert held_rack_links() == 20


def test_the_other_two_racks_go_live_on_the_nominal_clock():
    nominal = simulate()[-1]
    two = _by_phase()["two-online"]
    assert two.site_hours == nominal.site_hours
    assert two.racks_online == len(OTHER_RACKS) == 2
    assert two.held_racks == [HELD_RACK]
    assert two.switching_tbps == nominal.switching_tbps


def test_the_held_rack_is_late():
    record, no_record = clocks()
    assert record.site_hours > 6.5
    assert record.site_hours == trace()[-1].site_hours == 9.0
    assert no_record.what_if and no_record.links_tested == held_rack_links()
    assert no_record.site_hours == 14.0
    assert no_record.hours_over_claim == 7.5


def test_shared_steps_are_the_default_ones_and_the_clock_only_advances():
    states = trace()
    for mine, theirs in zip(states, simulate()):
        if theirs.phase == "verify":
            break
        assert theirs.model_dump().items() <= mine.model_dump().items()
    assert [s.step for s in states] == list(range(len(states)))
    order = [SCENARIO_PHASES.index(s.phase) for s in states]
    assert order == sorted(order) and set(order) == set(range(len(SCENARIO_PHASES)))
    hours = [s.elapsed_hours for s in states]
    assert hours == sorted(hours)
    assert_deterministic(trace)


def test_routes():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == ["delivery", "loose-in-transit"]
    assert client.get("/api/delivery?scenario=nope").status_code == 404
    default = client.get("/api/delivery")
    assert client.get("/api/delivery?scenario=delivery").content == default.content
    assert "heldRacks" not in default.json()["trace"][0]
    for level in LEVELS:
        body = client.get(f"/api/delivery?scenario=loose-in-transit&level={level}").json()
        assert body["trace"][-1]["inRackConnectionsMadeOnSite"] == 1
        assert all(s["description"].strip() for s in body["trace"])
