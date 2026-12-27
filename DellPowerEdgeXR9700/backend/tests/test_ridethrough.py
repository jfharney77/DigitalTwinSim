"""Seconds to the limit when the pump stops (DCI-240)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import pumpstop, ridethrough
from app.engine import (R_PLATE_K_PER_W, SILICON_LIMIT_C, WARMED_MASS_J_PER_K,
                        simulate, weather_replay)
from app.main import app as api
from app.pumpstop import BUDGETS, pump_stop, sectors_for
from app.ridethrough import (PLATE_ONLY_J_PER_K, SILICON_J_PER_K, bracket,
                             rise_k, seconds_to_limit)
from app.tour import TOUR_RESPONSE
from twinkit.testing import assert_engine_is_pure


def _bracket(headroom, watts, shed=0.0):
    return bracket(headroom, watts, R_PLATE_K_PER_W, WARMED_MASS_J_PER_K, shed)


def test_the_modules_are_pure():
    assert_engine_is_pure(ridethrough)
    assert_engine_is_pure(pumpstop)


@pytest.mark.parametrize("headroom,watts,shed,low,high", [
    (2.3, 390, 0, 8.4, 32.5),  # the hot step's margin before DCI-188
    (26.3, 390, 0, 38.5, 255),
    (30.8, 385, 0, 43.7, 300),
    (2.3, 260, 130, 29, 188),
])
def test_the_specs_table(headroom, watts, shed, low, high):
    assert _bracket(headroom, watts, shed) == pytest.approx((low, high), abs=0.5)


def test_the_trace_carries_the_bracket_wherever_the_pump_runs():
    for s in simulate():
        if s.pump_percent == 0:
            assert s.pump_stop_seconds is None
            assert "pumpStopSeconds" not in s.model_dump(by_alias=True)
        else:
            assert s.pump_stop_seconds == _bracket(s.headroom_c, s.inside_watts)
    hot = next(s for s in simulate() if s.phase == "hotday")
    assert hot.pump_stop_seconds == pytest.approx((16.2, 77.5), abs=0.1)
    over = weather_replay("gray", "ew", "calm").state
    assert over.headroom_c < 0 and over.pump_stop_seconds == (0, 0)


def test_time_grows_with_margin_and_mass_and_falls_with_watts():
    def t(h=10, w=390, c=1000):
        return seconds_to_limit(h, w, c, R_PLATE_K_PER_W)
    assert t(5) < t(10) < t(20)
    assert t(c=400) < t(c=1000) < t(c=3600)
    assert t(w=500) < t(w=390) < t(w=200)


def test_the_closed_form_matches_a_stepped_integration():
    tau = SILICON_J_PER_K * R_PLATE_K_PER_W
    for c in (PLATE_ONLY_J_PER_K, WARMED_MASS_J_PER_K):
        coolant, silicon, dt = 0.0, 130 * R_PLATE_K_PER_W, 0.001
        start = silicon  # the shed plate step decays from here
        for _ in range(30_000):
            coolant += 260 / c * dt
            silicon += (coolant - silicon) / tau * dt
        assert silicon - start == pytest.approx(
            rise_k(30, 260, c, R_PLATE_K_PER_W, shed_watts=130), abs=0.01)


@pytest.mark.parametrize("phase", sorted(BUDGETS))
def test_the_scenario_never_passes_the_limit_and_sectors_only_fall(phase):
    r = pump_stop(phase)
    state = next(s for s in simulate() if s.phase == phase)
    assert len(r.runs) == 4
    for run in r.runs:
        first = run.points[0]
        assert (first.silicon_c, first.coolant_c, first.sectors_on_air) == (
            state.silicon_c, state.coolant_c, state.sectors_on_air)
        assert [p.seconds for p in run.points] == list(range(121))
        assert all(p.silicon_c <= SILICON_LIMIT_C for p in run.points)
        for field in ("sectors_on_air", "processor_watts"):
            values = [getattr(p, field) for p in run.points]
            assert values == sorted(values, reverse=True), field
        for p in run.points:
            if p.throttling:
                held = p.coolant_c + p.processor_watts * R_PLATE_K_PER_W
                assert held <= SILICON_LIMIT_C + 0.1
            if p.switched_off:
                assert p.processor_watts == p.sectors_on_air == 0
    # With only the throttle acting, the run reaches the limit when the closed
    # form says it does, at both ends.
    for run, seconds in zip([x for x in r.runs if not x.shed], r.throttle_only_seconds):
        if seconds < 120:
            assert run.limit_seconds == pytest.approx(seconds, abs=0.2)
        else:
            assert run.limit_seconds is None


def test_shedding_buys_time_and_empties_the_box_first():
    r = pump_stop()
    plate, _, plate_shed, _ = r.runs
    assert plate_shed.limit_seconds > plate.limit_seconds
    assert plate_shed.points[5].sectors_on_air == 0 < plate.points[5].sectors_on_air
    assert all(a < b for a, b in zip(r.throttle_only_seconds, r.shed_at_once_seconds))


def test_the_sector_rule_returns_the_traces_own_steps():
    assert (sectors_for(110), sectors_for(170), sectors_for(240)) == (0, 15, 15)


def test_the_copy_names_the_throttle_and_says_what_is_assumed():
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get("/api/pumpstop", params={"level": level}).json()
        assert "Dell publishes" in body["note"] and "assum" in body["note"]
        if level > 1:
            assert "throttle" in body["verdict"].lower()
    assert client.get("/api/pumpstop?phase=boot").status_code == 422


def test_the_tour_beat_quotes_the_trace():
    trace = simulate()
    beat = next(s for s in TOUR_RESPONSE.tour.steps if s.id == "if-the-pump-stopped")
    assert trace[beat.trace_cursor].phase == "hotday"
    for phase in ("hotday", "evening"):
        low, high = next(s for s in trace if s.phase == phase).pump_stop_seconds
        assert f"{int(low + 0.5)} to {int(high + 0.5)} seconds" in beat.script
