"""The maintenance-window planner (DCI-150): app/windows.py.

The trace is untouched (golden digests pin it); these tests pin the planner's
three ideas on today's fleet, a two-group toy and the seeded 48-server fleet,
and check LPT's bound and the window packing over many random instances."""

from __future__ import annotations

import itertools
import math
import random

import pytest
from fastapi.testclient import TestClient

import app.windows as windows_module
from app.engine import simulate
from app.main import app
from app.windows import (
    GroupLoad,
    Server,
    down_allowed,
    group_schedule,
    lockstep_minutes,
    lower_bound,
    makespan,
    plan,
    plan_for,
    reboot_minutes,
    seeded_fleet,
    todays_fleet,
    windows,
)
from twinkit.testing import assert_engine_is_pure


def test_module_is_pure():
    assert_engine_is_pure(windows_module)


def test_todays_fleet_matches_the_trace():
    """52 minutes under every rule, and one 120-minute window."""
    trace_minutes = []
    for s in simulate():
        if s.phase == "window":
            down = [d for d in s.devices if d.power == "rebooting"]
            if down:
                trace_minutes.append(max(d.downtime_minutes for d in down))
    p = plan_for("today")
    assert p.lockstep_minutes == 52 == sum(trace_minutes)
    assert p.independent_minutes == 52
    assert p.windows_needed == 1
    assert {g.group: g.makespan for g in p.groups} == {"Web": 43, "Database": 52, "Virtualization": 0}
    for k in (1, 2, 3):
        assert plan_for("today", max_down=k).windows_needed == 1


def test_two_group_toy_sum_of_maxima_against_maximum_of_sums():
    toy = [Server("a1", "A", 3), Server("a2", "A", 1), Server("a3", "A", 1),
           Server("b1", "B", 1), Server("b2", "B", 3), Server("b3", "B", 3)]
    assert [reboot_minutes(s) for s in toy] == [35, 17, 17, 17, 35, 35]
    assert lockstep_minutes(toy) == 105
    assert plan(toy).independent_minutes == 87


def test_down_allowed():
    assert down_allowed(16, 0.6) == 5
    assert down_allowed(16, 0.8) == 1
    assert down_allowed(2, 0.4) == 1
    assert down_allowed(2, 0.5) == 0
    assert down_allowed(9, 0.6) == 3  # 9*0.6/0.9 = 6 exactly, not 7
    assert down_allowed(4, 0.0) == 4
    assert down_allowed(4, 0.95) == 0


#: The seeded fleet (xorshift32, seed 150). Spec scratch run gave 515 / 407 /
#: 208 / 147 / 104 on a different generator; this seed's numbers are pinned.
SEEDED = {1: (398, 398, 4), 2: (199, 199, 2), 3: (138, 133, 2), 4: (104, 100, 1)}


def test_seeded_fleet_table():
    fleet = seeded_fleet()
    assert len(fleet) == 48 and {s.updates for s in fleet} == {1, 2, 3}
    assert lockstep_minutes(fleet) == 470
    for k, (minutes, bound, wins) in SEEDED.items():
        p = plan_for("seeded48", max_down=k)
        assert (p.independent_minutes, p.independent_lower_bound, p.windows_needed) == (minutes, bound, wins)
        assert all(g.makespan >= g.lower_bound for g in p.groups)


def test_blocked_group_is_never_scheduled():
    pair = [Server("p1", "Pair", 2), Server("p2", "Pair", 1)]
    p = plan(pair, [GroupLoad("Pair", 0.5)])
    (g,) = p.groups
    assert g.down_allowed == 0
    assert g.blocked and "moving load" in g.blocked
    assert g.lanes == [] and g.windows == []
    assert p.windows_needed is None


def test_reboot_longer_than_window_is_blocked():
    p = plan([Server("x", "G", 3)], window_min=30)
    assert p.groups[0].blocked and "does not fit" in p.groups[0].blocked
    with pytest.raises(ValueError):
        windows([35], 1, 30)


def _opt(jobs: list[int], k: int) -> int:
    best = math.inf
    for assign in itertools.product(range(k), repeat=len(jobs)):
        loads = [0] * k
        for t, lane in zip(jobs, assign):
            loads[lane] += t
        best = min(best, max(loads))
    return best


def test_lpt_within_graham_bound_of_the_optimum():
    """LPT <= (4/3 - 1/(3k)) * OPT, against brute force on small instances."""
    rng = random.Random(150)
    for _ in range(400):
        k = rng.randint(1, 3)
        jobs = [rng.choice((17, 26, 35)) if rng.random() < 0.7 else rng.randint(1, 60)
                for _ in range(rng.randint(1, 7))]
        lanes = group_schedule(jobs, k)
        assert sorted(t for lane in lanes for t in lane) == sorted(jobs)
        opt = _opt(jobs, k)
        assert lower_bound(jobs, k) <= opt <= makespan(lanes)
        assert 3 * k * makespan(lanes) <= (4 * k - 1) * opt


def test_window_packing_never_crosses_a_window_end():
    rng = random.Random(1500)
    for _ in range(500):
        w = rng.choice((60, 90, 120, 240))
        k = rng.randint(1, 5)
        jobs = [rng.randint(1, w) for _ in range(rng.randint(0, 40))]
        packed = windows(jobs, k, w)
        assert sorted(t for win in packed for lane in win for t in lane) == sorted(jobs)
        for win in packed:
            assert 1 <= len(win) <= k
            assert all(sum(lane) <= w for lane in win)
        if jobs:
            assert len(packed) >= math.ceil(sum(jobs) / (k * w))


def test_plan_names_every_server_once():
    for fleet in ("today", "seeded48"):
        for k in (1, 2, 4):
            p = plan_for(fleet, max_down=k)
            servers = todays_fleet() if fleet == "today" else seeded_fleet()
            work = sorted(s.id for s in servers if s.updates)
            in_lanes = sorted(s.id for g in p.groups for lane in g.lanes for s in lane)
            in_windows = sorted(s.id for g in p.groups for w in g.windows for lane in w for s in lane)
            assert in_lanes == work == in_windows


def test_plan_endpoint():
    client = TestClient(app)
    r = client.post("/api/plan", json={})
    assert r.status_code == 200
    body = r.json()
    assert body["lockstepMinutes"] == 52 and body["windowsNeeded"] == 1
    r = client.post("/api/plan", json={
        "fleet": "seeded48", "windowMinutes": 120, "ceiling": 0.9,
        "loads": [{"group": "Web", "utilization": 0.6}, {"group": "Database", "utilization": 0.8},
                  {"group": "Virtualization", "utilization": 0.5}],
    })
    assert r.status_code == 200
    downs = {g["group"]: g["downAllowed"] for g in r.json()["groups"]}
    assert downs == {"Web": 5, "Database": 1, "Virtualization": 7}
    assert client.post("/api/plan", json={"fleet": "nope"}).status_code == 422
