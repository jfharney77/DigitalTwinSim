"""The fleet rescue plan (DCI-194): the twin's truth table turned into a share
of laptops, and the trace's minutes turned into technician time."""

from __future__ import annotations

import inspect
import random

import pytest
from fastapi.testclient import TestClient

import app.fleet as fleet
from app.engine import simulate
from app.fleet import FleetShares, build_fleet, plan, reachable_share, rescue_minutes
from app.main import app as api
from app.models import FleetRequest
from twinkit.testing import assert_engine_is_pure


def _closed_form(s: FleetShares) -> float:
    return s.provisioned * s.wifi * (s.on + (1 - s.on) * s.ac)


def test_enumeration_equals_the_closed_form():
    rng = random.Random(194)
    for _ in range(200):
        s = FleetShares(rng.random(), rng.random(), rng.random(), rng.random())
        assert reachable_share(s) == pytest.approx(_closed_form(s), abs=1e-12)


def test_the_share_comes_from_reachable_and_not_a_copy_of_it(monkeypatch):
    """Change the rule and the share moves with it."""
    shares = FleetShares(0.9, 0.85, 0.0, 0.6)
    monkeypatch.setattr(fleet, "reachable", lambda **kw: (False, True))
    assert reachable_share(shares) == pytest.approx(1.0)
    monkeypatch.setattr(fleet, "reachable", lambda **kw: (False, False))
    assert reachable_share(shares) == 0.0
    assert "reachable(" in inspect.getsource(fleet.reachable_share)


def test_rescue_minutes_are_read_from_the_trace():
    assert rescue_minutes() == 37
    trace = simulate()
    out_of_band = sum(s.duration_minutes for s in trace if s.channel == "out-of-band")
    hand_back = trace[-1]
    # Thirty-five of the thirty-seven are out-of-band; the hand-back is not.
    assert out_of_band == 35 == fleet.out_of_band_minutes()
    assert hand_back.phase == "handback" and hand_back.channel == "in-band"
    assert out_of_band + hand_back.duration_minutes == rescue_minutes()
    assert rescue_minutes(repair_minutes=0) == 12


@pytest.mark.parametrize(
    "ac, share, rescued, shipped, rounds, wall",
    [
        (0.60, 0.459, 918, 1082, 46, 1702),
        (0.95, 0.72675, 1454, 546, 73, 2701),
    ],
)
def test_the_worked_case(ac, share, rescued, shipped, rounds, wall):
    p = plan(2000, FleetShares(0.90, 0.85, 0.0, ac), 20)
    assert p.share == pytest.approx(share)
    assert (p.reachable, p.rescued, p.shipped, p.rounds, p.wall_minutes) == (
        rescued, rescued, shipped, rounds, wall,
    )


def test_two_working_days_cap_the_team_whatever_the_script():
    assert fleet.per_technician_by(16) == 25
    for ac in (0.60, 0.95):
        p = plan(2000, FleetShares(0.90, 0.85, 0.0, ac), 20, deadline_h=16)
        assert p.rescued == 500 and p.shipped == 1500


def test_a_scripted_repair_is_the_stated_illustration():
    p = plan(2000, FleetShares(0.90, 0.85, 0.0, 0.95), 20, repair_minutes=0)
    assert p.wall_minutes == 876


def test_technicians_change_the_time_and_not_the_boxes():
    shares = FleetShares(0.90, 0.85, 0.0, 0.60)
    few, many = plan(2000, shares, 10), plan(2000, shares, 200)
    assert few.shipped == many.shipped and few.wall_minutes > many.wall_minutes


def test_the_response_has_two_rows_and_the_shipped_count_follows_the_ac_share():
    shipped = []
    for ac in (0.0, 0.3, 0.6, 0.9):
        r = build_fleet(FleetRequest(ac=ac))
        assert [row.id for row in r.rows] == ["today", "script"]
        shipped.append(r.rows[0].shipped)
    assert shipped == sorted(shipped, reverse=True) and len(set(shipped)) == 4
    # The script never lowers a fleet's share on AC.
    assert build_fleet(FleetRequest(ac=1.0)).rows[1].ac == 1.0


def test_the_fleet_module_is_pure():
    assert_engine_is_pure(fleet, also_ban=("random",))


def test_the_endpoints():
    client = TestClient(api)
    base = client.get("/api/fleet").json()
    assert [r["shipped"] for r in base["rows"]] == [1082, 546]
    assert base["rescueMinutes"] == 37
    # The echoed request posts back to the same answer at every level.
    for level in (1, 3, 5):
        got = client.post(f"/api/fleet?level={level}", json=base["request"]).json()
        assert got["rows"] == base["rows"], level
        assert ("made up" if level == 1 else "illustrat") in got["intro"].lower(), level
    deadline = client.post("/api/fleet", json={**base["request"], "deadlineH": 16}).json()
    assert deadline["perTechnician"] == 25
    assert [r["rescued"] for r in deadline["rows"]] == [500, 500]
    assert client.post("/api/fleet", json={"ac": 1.5}).status_code == 422
    assert client.post("/api/fleet", json={"technicians": 0}).status_code == 422
