"""The fan-stops failure scenario (DCI-345): the 25 W row at its steady
state, the fan stopped, the trip point reached, and the 15 W row.

Every temperature is the engine's first-order model on illustrative
constants. What is pinned here is the arithmetic, and the one claim the
scenario exists for: on the trip step the module is under its row's budget
and throttled.
"""

from __future__ import annotations

from math import exp, log

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import (
    AMBIENT_C,
    MODE,
    R_TH_FAN_C_PER_W,
    R_TH_NO_FAN_C_PER_W,
    TAU_MINUTES,
    THROTTLE_TRIP_C,
    hold_watts,
    max_ambient_c,
    minutes_to_trip,
    next_temp,
    simulate,
    steady_temp,
    token_rate,
)
from app.leveling import resolve
from app.main import app
from app.scenarios import (
    FAN_STOPS,
    FAN_STOPS_PHASES,
    FAN_STOPS_SCENARIO,
    simulate_fan_stops,
    simulate_model_does_not_fit,
    throttled_rate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_trace_invariants,
)

# The fan-stop step is the instant the fan stops, so the clock holds still
# across it.
PROFILE = TraceProfile(phases=FAN_STOPS_PHASES, anatomy=ANATOMY, strict_clock=False)


def _at(phase: str):
    (state,) = [s for s in simulate_fan_stops() if s.phase == phase]
    return state


# --- the helpers --------------------------------------------------------------


def test_the_spec_figures_from_the_engines_constants():
    assert steady_temp(24.0) == pytest.approx(70.6)
    assert steady_temp(24.0, R_TH_NO_FAN_C_PER_W) == pytest.approx(106.6)
    assert steady_temp(14.5, R_TH_NO_FAN_C_PER_W) == pytest.approx(74.3)
    assert minutes_to_trip(70.6, 24.0, R_TH_NO_FAN_C_PER_W) == pytest.approx(4.67, abs=0.05)
    assert hold_watts(R_TH_NO_FAN_C_PER_W) == pytest.approx(21.76, abs=0.05)
    assert max_ambient_c(24.0) == pytest.approx(53.4)
    assert steady_temp(24.0, ambient_c=40.0) == pytest.approx(85.6)


def test_minutes_to_trip_is_the_closed_form_and_lands_on_the_trip():
    t = minutes_to_trip(70.6, 24.0, R_TH_NO_FAN_C_PER_W)
    assert t == pytest.approx(TAU_MINUTES * log(36.0 / 7.6))
    assert next_temp(70.6, 24.0, t, R_TH_NO_FAN_C_PER_W) == pytest.approx(THROTTLE_TRIP_C)


def test_minutes_to_trip_at_and_below_the_trip():
    assert minutes_to_trip(99.0, 24.0, R_TH_NO_FAN_C_PER_W) == 0.0
    assert minutes_to_trip(120.0, 1.0, R_TH_NO_FAN_C_PER_W) == 0.0
    # A load that settles under the trip never reaches it.
    assert minutes_to_trip(52.0, 14.5, R_TH_NO_FAN_C_PER_W) is None
    assert minutes_to_trip(70.6, 24.0, R_TH_FAN_C_PER_W) is None
    # A warmer room shortens the wait.
    assert minutes_to_trip(70.6, 24.0, R_TH_NO_FAN_C_PER_W, ambient_c=40.0) < 4.0


def test_hold_watts_settles_exactly_at_the_trip():
    for r_th in (R_TH_FAN_C_PER_W, R_TH_NO_FAN_C_PER_W):
        for ambient in (AMBIENT_C, 40.0):
            assert steady_temp(hold_watts(r_th, ambient), r_th, ambient) == pytest.approx(
                THROTTLE_TRIP_C
            )
    assert steady_temp(24.0, ambient_c=max_ambient_c(24.0)) == pytest.approx(THROTTLE_TRIP_C)


def test_the_ambient_argument_defaults_to_the_old_behaviour():
    assert steady_temp(24.0) == steady_temp(24.0, R_TH_FAN_C_PER_W, AMBIENT_C)
    assert next_temp(50.0, 24.0, 2.0) == next_temp(50.0, 24.0, 2.0, R_TH_FAN_C_PER_W, AMBIENT_C)


# --- the trace ------------------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_fan_stops(), PROFILE)
    assert_deterministic(simulate_fan_stops)


def test_five_steps_with_the_temperatures_and_times_of_the_spec():
    trace = simulate_fan_stops()
    assert [s.phase for s in trace] == FAN_STOPS_PHASES
    assert [s.junction_temp_c for s in trace] == [70.6, 70.6, 88.1, 99.0, 75.2]
    start = trace[1].elapsed_minutes
    assert [round(s.elapsed_minutes - start, 1) for s in trace[1:]] == [0.0, 2.0, 4.7, 14.7]
    assert [s.fan_percent for s in trace] == [80, 0, 0, 0, 0]


def test_each_temperature_is_next_temp_over_the_step():
    full = 24.0
    climb = 106.6 - 36.0 * exp(-2.0 / TAU_MINUTES)
    assert _at("climb").junction_temp_c == round(climb, 1)
    assert _at("climb").junction_temp_c == round(
        next_temp(70.6, full, 2.0, R_TH_NO_FAN_C_PER_W), 1
    )
    cooled = next_temp(THROTTLE_TRIP_C, 14.5, 10.0, R_TH_NO_FAN_C_PER_W)
    assert _at("retreat").junction_temp_c == round(cooled, 1)


def test_throttled_only_at_the_trip_step():
    assert [s.throttled for s in simulate_fan_stops()] == [False, False, False, True, False]
    assert _at("trip").junction_temp_c == THROTTLE_TRIP_C


def test_the_trip_step_is_under_its_budget_and_throttled():
    """THE point: inside the row's budget, and too hot to stay at it."""
    trip = _at("trip")
    assert trip.power_mode == "25W" and trip.mode_budget_watts == 25
    assert trip.throttled
    assert trip.watts_over_mode_budget == 0
    assert trip.module_watts == 21.7 < trip.mode_budget_watts
    assert trip.headroom_watts == 3.3
    # The held ledger is the largest tenth of a watt the bare heatsink
    # carries at the trip, and it does settle under it.
    limit = hold_watts(R_TH_NO_FAN_C_PER_W)
    assert limit - 0.1 < trip.module_watts <= limit
    assert steady_temp(trip.module_watts, R_TH_NO_FAN_C_PER_W) < THROTTLE_TRIP_C
    assert steady_temp(trip.module_watts + 0.1, R_TH_NO_FAN_C_PER_W) > THROTTLE_TRIP_C
    assert trip.module_watts == round(
        trip.cpu_watts + trip.gpu_watts + trip.memory_watts + trip.soc_watts, 1
    )


def test_the_throttled_rate_is_the_line_at_the_scaled_gpu_clock():
    trip = _at("trip")
    mode = MODE["super-25w"]
    scaled = mode.model_copy(update={"gpu_max_mhz": 918.0 * 12.0 / 14.0})
    assert trip.tokens_per_second == token_rate(scaled) == 34.3
    assert token_rate(MODE["super-15w"]) < trip.tokens_per_second < token_rate(mode)
    same = dict(cpu=3.5, gpu=14.0, memory=3.5, soc=3.0)
    assert throttled_rate(mode, same, same) == token_rate(mode)


def test_the_15_w_row_recovers_with_the_fan_still_stopped():
    retreat = _at("retreat")
    assert retreat.power_mode == "15W" and retreat.fan_percent == 0
    assert not retreat.throttled
    assert steady_temp(retreat.module_watts, R_TH_NO_FAN_C_PER_W) == pytest.approx(74.3)
    assert 74.3 < retreat.junction_temp_c < THROTTLE_TRIP_C
    assert retreat.tokens_per_second == 27.7
    assert retreat.settings_changed == 0


def test_no_part_changes_and_the_budget_is_kept_on_every_step():
    for s in simulate_fan_stops():
        assert s.hardware_changed == 0, s.step
        assert s.watts_over_mode_budget == 0, s.step
        assert s.module_watts <= s.mode_budget_watts, s.step
        assert s.memory_used_gb == 4.2 and s.memory_total_gb == 8, s.step
        assert s.loads_refused == 0 and s.memory_short_gb == 0, s.step


def test_the_opening_step_is_the_healthy_steady_state_settled():
    healthy = {s.phase: s for s in simulate()}["steady"]
    opening = _at("steady")
    for field in ("power_mode", "module_watts", "cpu_watts", "gpu_watts",
                  "memory_watts", "soc_watts", "tokens_per_second",
                  "active_regions", "settings_changed"):
        assert getattr(opening, field) == getattr(healthy, field), field
    assert opening.junction_temp_c == round(steady_temp(healthy.module_watts), 1)


def test_the_trip_is_the_unique_longest_stage():
    trace = simulate_fan_stops()
    longest = max(s.cycle_cost for s in trace)
    assert [s.phase for s in trace if s.cycle_cost == longest] == ["trip"]


def test_the_other_traces_did_not_move():
    assert all(not s.throttled for s in simulate())
    assert all(not s.throttled for s in simulate_model_does_not_fit())


# --- the copy ---------------------------------------------------------------------


def test_prose_is_authored_at_all_five_levels():
    texts = [s.description for s in simulate_fan_stops()]
    sc = FAN_STOPS_SCENARIO
    texts += [sc.summary, sc.intro, sc.intro_title, sc.telemetry_note]
    for text in texts:
        levels = [resolve(text, level) for level in (1, 2, 3, 4, 5)]
        assert levels[2] == text
        assert len(set(levels)) == 5
        assert len(levels[0]) > len(levels[4])


def test_the_copy_says_what_is_estimated():
    assert "our estimate" in resolve(FAN_STOPS_SCENARIO.intro, 1)
    assert "illustrative" in resolve(FAN_STOPS_SCENARIO.intro, 3)
    assert "assumption" in resolve(_at("trip").description, 3)
    assert "99.5" in resolve(_at("trip").description, 3)
    assert FAN_STOPS_SCENARIO.sources


# --- the endpoints ----------------------------------------------------------------


def test_the_endpoint_serves_the_scenario():
    client = TestClient(app)
    body = client.get(f"/api/powermode?scenario={FAN_STOPS}").json()
    assert body["scenario"] == FAN_STOPS
    assert [s["phase"] for s in body["trace"]] == FAN_STOPS_PHASES
    assert body["trace"][3]["throttled"] is True
    assert body["trace"][3]["wattsOverModeBudget"] == 0
    assert body["rateRoof"] is None
    listed = client.get("/api/scenarios").json()
    (entry,) = [s for s in listed if s["id"] == FAN_STOPS]
    assert entry["phases"] == FAN_STOPS_PHASES and len(entry["sources"]) == 2
