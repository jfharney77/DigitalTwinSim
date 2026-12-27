"""A failed fan (TI-106): the same failure is absorbed without the rear module
and leaves no margin with it. All of it is the twin's airflow, not Dell's."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import TraceProfile, assert_trace_invariants
from twinkit.viz import assert_viz

from app.anatomy import ANATOMY
from app.engine import (
    FANS,
    HDD_LIMIT_C,
    MIN_FANS_ALIVE,
    judge,
    m_cp_for,
    margins,
    room_limit_c,
    settle,
    simulate,
    zones,
)
from app.main import app
from app.rules import CONFIG_IDS, TDPS, Build

client = TestClient(app)

FAIL_PHASES = ["build", "rules", "front-row", "middle-row", "processors", "rear-module",
               "fans-settle", "fan-fails", "fans-resettle", "exhaust"]
PROFILE = TraceProfile(phases=FAIL_PHASES, anatomy=ANATOMY)
BUILDS = [Build(), Build(rear=False), Build(room_c=25), Build(tdp=185, config="cfg2"),
          Build(tdp=150, config="cfg3", gpu="a2", room_c=30)]


@pytest.mark.parametrize("fans_alive", [5, 4])
@pytest.mark.parametrize("build", BUILDS)
def test_trace_invariants_with_a_failed_fan(build, fans_alive):
    trace = simulate(build, fans_alive)
    assert_trace_invariants(trace, PROFILE)
    assert [s.phase for s in trace] == FAIL_PHASES


@pytest.mark.parametrize("build", BUILDS)
def test_the_steps_before_the_failure_are_the_healthy_ones(build):
    assert simulate(build, 5)[:7] == simulate(build)[:7]


def test_default_build_one_fan_failed_is_over_limit_at_a_rear_disk():
    fail = judge(Build(), 5).fan_failure
    assert (fail.sets_fans, fail.binding_part, fail.fan_duty_pct) == ("over-limit", "rear-disk", 100.0)
    rear = next(m for m in fail.margins if m.part == "rear-disk")
    assert rear.margin_k == -1.2 and rear.temp_c == 61.2 and rear.limit_c == HDD_LIMIT_C
    assert fail.verdict.startswith("No margin left")
    assert [m.part for m in fail.margins if m.margin_k < 0] == ["rear-disk"]


def test_two_fans_out_is_clearly_over():
    fail = judge(Build(), 4).fan_failure
    assert fail.two_out_part == "rear-disk" and fail.two_out_margin_k == -7.4
    assert fail.verdict.startswith("Over the limit")


def test_without_the_rear_module_the_same_failure_is_absorbed():
    duty, setter = settle(Build(rear=False), 5)
    assert duty < 1.0 and setter != "over-limit"
    assert max(margins(zones(Build(rear=False), duty, 5)).values()) <= 1e-6


@pytest.mark.parametrize("cfg", CONFIG_IDS)
@pytest.mark.parametrize("tdp", TDPS)
def test_disks_never_cool_when_fans_are_removed_at_full_duty(tdp, cfg):
    for rear in (True, False):
        b = Build(tdp=tdp, config=cfg, rear=rear)
        run = [zones(b, 1.0, n) for n in range(FANS, MIN_FANS_ALIVE - 1, -1)]
        for more, fewer in zip(run, run[1:]):
            assert fewer.front_disk > more.front_disk and fewer.middle_disk > more.middle_disk
            assert more.rear_disk is None or fewer.rear_disk > more.rear_disk
            assert fewer.m_cp < more.m_cp


def test_flow_scales_with_the_running_fans():
    assert m_cp_for(1.0, 1.0, 5) == pytest.approx(m_cp_for(1.0) * 5 / 6)
    assert zones(Build(), 1.0, FANS) == zones(Build(), 1.0)


@pytest.mark.parametrize("fans_alive", [5, 4])
@pytest.mark.parametrize("build", BUILDS)
def test_the_planner_room_limit_holds_and_one_degree_more_does_not(build, fans_alive):
    n = room_limit_c(build, fans_alive)
    over = lambda room: max(margins(zones(build._replace(room_c=room), 1.0, fans_alive)).values())
    assert over(n) <= 0 < over(n + 1)
    assert judge(build, fans_alive).fan_failure.room_limit_c == n


def test_the_default_planner_line():
    fail = judge(Build(), 5).fan_failure
    assert (fail.room_limit_c, fail.room_limit_no_rear_c) == (33, 50)
    assert "33 °C" in fail.planner and fail.planner.startswith("Rear module fitted")


def test_heat_still_balances_after_the_failure():
    last = simulate(Build(), 5)[-1]
    assert abs(last.exhaust_c - (last.inlet_c + last.system_watts / last.m_cp_w_per_k)) <= 0.1


def test_a_refused_build_has_no_failure_to_follow():
    b = Build(tdp=185, config="cfg2", room_c=45)
    assert len(simulate(b, 5)) == 2 and judge(b, 5).fan_failure is None


@pytest.mark.parametrize("fans_alive", [3, 7])
def test_fans_alive_is_bounded(fans_alive):
    with pytest.raises(ValueError):
        simulate(Build(), fans_alive)


def test_the_route_adds_the_failure_only_when_asked():
    healthy = client.get("/api/airflow").json()
    assert "fanFailure" not in healthy["build"] and len(healthy["trace"]) == 8
    failed = client.get("/api/airflow?fail=1").json()
    assert failed["build"].pop("fanFailure")["fansAlive"] == 5
    assert failed["build"] == healthy["build"] and len(failed["trace"]) == 10
    assert client.post("/api/airflow?fail=1", json={}).json() == client.get("/api/airflow?fail=1").json()
    assert_viz(client.get("/api/airflow?fail=1").json(), tolerance=0.11)


@pytest.mark.parametrize("value", ["0", "2", "true", ""])
def test_any_other_fail_value_is_a_404(value):
    assert client.get(f"/api/airflow?fail={value}").status_code == 404
    assert client.post(f"/api/airflow?fail={value}", json={}).status_code == 404
