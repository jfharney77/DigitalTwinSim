"""The cold start with a leak to the shell (TI-037)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import coldstart as module
from app.coldstart import HEATER_W, STANDBY_W, coldstart, preheat_time
from app.engine import RATED_MIN_C, WARMED_MASS_J_PER_K, simulate
from app.main import app as api
from twinkit.testing import assert_engine_is_pure


def test_the_module_is_pure():
    assert_engine_is_pure(module)


def test_with_no_leak_the_panel_agrees_with_the_trace():
    trace = simulate()
    by_phase = {s.phase: s for s in trace}
    took = by_phase["preheat"].elapsed_seconds - by_phase["standby"].elapsed_seconds
    panel = coldstart()
    assert panel.preheat_seconds == panel.lossless_seconds == took == 1075
    assert panel.verdict == "lossless" and panel.settle_c is None
    assert panel.power_watts == STANDBY_W + HEATER_W == by_phase["preheat"].warming_watts


@pytest.mark.parametrize("leak,seconds", [(1, 1276), (2, 1636), (3, 2711)])
def test_the_specs_table(leak, seconds):
    assert coldstart(leak).preheat_seconds == pytest.approx(seconds, abs=1)


def test_time_rises_with_the_leak_and_stops_existing_at_the_limit():
    limit = 134 / 40
    times = [preheat_time(g / 100, 134, 40) for g in range(0, 335)]
    assert all(a < b for a, b in zip(times, times[1:]))
    for leak in (limit, 3.36, 4, 20):
        r = coldstart(leak)
        assert r.preheat_seconds is None and r.verdict == "never"
        assert r.settle_c == pytest.approx(RATED_MIN_C + 134 / leak, abs=0.01)
        assert all(p.temperature_c <= r.threshold_c + 1e-6 for p in r.curve)
    assert coldstart().limit_leak_w_per_k == limit


@pytest.mark.parametrize("leak", [0.0, 1.0, 3.0, 4.0])
def test_stored_plus_leaked_is_heater_plus_standby(leak):
    r = coldstart(leak)
    for p in r.curve:
        assert p.stored_joules + p.leaked_joules == pytest.approx(p.supplied_joules, abs=1)
        assert p.supplied_joules == pytest.approx(r.power_watts * p.seconds, abs=1)


@pytest.mark.parametrize("leak", [1.0, 3.0, 4.0])
def test_the_closed_form_matches_a_stepped_integration(leak):
    r = coldstart(leak)
    end = r.curve[-1]
    n = 200_000
    dt = end.seconds / n
    temp, leaked = r.ambient_c, 0.0
    for _ in range(n):
        out = leak * (temp - r.ambient_c)
        temp += (r.power_watts - out) * dt / WARMED_MASS_J_PER_K
        leaked += out * dt
    assert temp == pytest.approx(end.temperature_c, abs=0.01)
    assert leaked == pytest.approx(end.leaked_joules, rel=1e-4)
    if r.verdict == "reaches":
        assert end.temperature_c == pytest.approx(r.threshold_c, abs=1e-3)


def test_a_colder_start_or_a_weaker_heater_lowers_the_limit():
    assert coldstart(ambient_c=-40).limit_leak_w_per_k < coldstart(ambient_c=-20).limit_leak_w_per_k
    assert coldstart(heater_w=80).limit_leak_w_per_k < coldstart(heater_w=120).limit_leak_w_per_k


def test_a_start_already_warm_needs_no_preheat():
    r = coldstart(2.0, ambient_c=0.0)
    assert r.preheat_seconds == 0 and r.limit_leak_w_per_k is None


def test_the_route_levels_the_prose_and_bounds_its_inputs():
    client = TestClient(api)
    one = client.get("/api/coldstart", params={"leak": 2, "level": 1}).json()
    five = client.get("/api/coldstart", params={"leak": 2, "level": 5}).json()
    assert one["preheatSeconds"] == five["preheatSeconds"] == 1636
    assert len(one["note"]) > len(five["note"])
    assert one["verdictText"] != five["verdictText"]
    for bad in ({"leak": -1}, {"ambient": -41}, {"heater": 301}):
        assert client.get("/api/coldstart", params=bad).status_code == 422
