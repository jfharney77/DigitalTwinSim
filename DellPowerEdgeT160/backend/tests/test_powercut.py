"""The power-cut scenario (TI-117)."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

from app import powercut as pc
from app.anatomy import ANATOMY
from app.engine import BUILDS, TRACED_BUILD, simulate
from app.leveling import LEVELS
from app.main import app
from app.viz import CUT_VIZ
from twinkit.testing import assert_engine_is_pure
from twinkit.viz import assert_viz

CUTS = (1, 2, 30, 38, 40, 42, 45, 240, 1440)
BATTERIES = (0, 1, 5, 10, 11, 100, 1000)
CASES = list(itertools.product(CUTS, BATTERIES, pc.RESTART_CHOICES))


def test_module_is_pure():
    assert_engine_is_pure(pc)


def test_ride_through_by_hand():
    # 100 Wh x 0.85 / 120 W = 0.7083 h
    assert pc.ride_through_minutes(100, 120) == pytest.approx(42.5)
    assert pc.ride_through_minutes(0, 120) == 0
    with pytest.raises(ValueError):
        pc.ride_through_minutes(-1, 120)
    with pytest.raises(ValueError):
        pc.ride_through_minutes(10, 0)


@pytest.mark.parametrize("cut", CUTS)
def test_with_no_ups_every_build_is_down_at_least_the_length_of_the_cut(cut):
    for build in BUILDS:
        p = pc.plan(build, cut, 0)
        assert p.outcome == pc.HARD
        assert p.downtime_minutes == pytest.approx(cut + 1.5 + pc.BOOT_MINUTES)
        assert not p.needs_a_person  # it was running when it lost power


def test_a_battery_that_covers_the_cut_costs_nothing():
    p = pc.plan(TRACED_BUILD, 2, 100)
    assert p.outcome == pc.RODE and p.downtime_minutes == 0


def test_downtime_starts_when_the_battery_empties_less_the_shutdown():
    p = pc.plan(TRACED_BUILD, 240, 100)
    assert p.outcome == pc.CLEAN
    assert p.down_at == pytest.approx(42.5 - pc.SHUTDOWN_MINUTES)
    # 240 - 37.5, then 30 min for someone to press the button, then 5 to boot.
    assert p.downtime_minutes == pytest.approx(237.5)
    assert pc.plan(TRACED_BUILD, 240, 100, "on").downtime_minutes == pytest.approx(209.0)


def test_a_battery_too_small_to_shut_down_in_stops_hard():
    p = pc.plan(TRACED_BUILD, 240, 5)
    assert p.ride_minutes < pc.SHUTDOWN_MINUTES
    assert p.outcome == pc.HARD


def test_spare_supply_and_second_server_fare_no_better_than_the_traced_build():
    rows = {r.id: r for r in pc.cut_rows()}
    for other in ("spare-on-shelf", "second-server"):
        for field in ("short_downtime_hours", "long_downtime_hours"):
            assert getattr(rows[other], field) == getattr(rows["as-traced"], field)
    assert set(rows) == {b.id for b in BUILDS} | {"with-ups"}
    assert rows["with-ups"].short_downtime_hours == 0
    assert rows["with-ups"].long_downtime_hours < rows["as-traced"].long_downtime_hours


@pytest.mark.parametrize("cut,ups,restart", CASES)
def test_every_trace_holds_its_ledgers(cut, ups, restart):
    trace = pc.simulate_cut(cut, ups, restart)
    plan = pc.plan(TRACED_BUILD, cut, ups, restart)
    regions = {r.id for r in ANATOMY.regions}
    assert [s.step for s in trace] == list(range(len(trace)))
    assert trace[0].phase == "working" and trace[-1].phase == "recovered"
    for before, after in zip(trace, trace[1:]):
        assert after.elapsed_hours >= before.elapsed_hours
        assert after.downtime_hours >= before.downtime_hours
    for s in trace:
        assert set(s.active_regions) <= regions
        assert s.exposed_single_points == 2
        assert s.downtime_hours == s.unplanned_downtime_hours + s.planned_downtime_hours
        assert s.wall_watts == s.dc_watts + s.conversion_loss_watts >= s.dc_watts
    assert trace[-1].downtime_hours == pytest.approx(plan.downtime_minutes / 60)
    assert (trace[-1].array_state == "unknown") == (plan.outcome == pc.HARD)
    assert_viz({
        "viz": CUT_VIZ.model_dump(by_alias=True),
        "trace": [s.model_dump(by_alias=True) for s in trace],
    })


def test_the_year_is_untouched_by_the_scenario():
    before = [s.model_dump() for s in simulate()]
    pc.simulate_cut(240, 100)
    assert [s.model_dump() for s in simulate()] == before


def test_routes():
    client = TestClient(app)
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["power-cut"]
    assert "scenario" not in client.get("/api/office").json()
    assert client.get("/api/office?scenario=nope").status_code == 404
    assert client.get("/api/office?scenario=power-cut&ups=-1").status_code == 422
    body = client.get("/api/office?scenario=power-cut&cut=2&ups=100").json()
    assert body["cut"]["outcome"] == "rode-through"
    assert len(body["cutRows"]) == len(BUILDS) + 1


def test_every_choice_serves_at_every_level():
    """No LevelingConflict between combinations that share standard text."""
    client = TestClient(app)
    for cut, ups, restart, level in itertools.product(CUTS, BATTERIES, pc.RESTART_CHOICES, LEVELS):
        url = f"/api/office?scenario=power-cut&cut={cut}&ups={ups}&restart={restart}&level={level}"
        assert client.get(url).status_code == 200, url
