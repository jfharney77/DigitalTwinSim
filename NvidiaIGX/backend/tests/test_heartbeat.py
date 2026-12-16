"""The heartbeat window sized from both sides (DCI-149). The test names
state the claims."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app.engine import STOP_LATENCY_MS, STOP_LEDGER, simulate
from app.heartbeat import (
    DEFAULT_STOPPING_MS,
    EMPIRICAL,
    INDEPENDENT,
    PAUSES,
    PERIODS_MS,
    cumulative_stop_ms,
    detect_ms,
    empirical_tail,
    exp_tail,
    false_stops_indep,
    false_stops_pauses,
    heartbeat_response,
    pause_window_needed,
    plan,
    planned_ledger,
    safety_distance_mm,
    smallest_beats,
    stop_latency_ms,
    table,
)
from app.main import app
from twinkit.testing import assert_engine_is_pure


def test_the_module_is_as_pure_as_the_engine():
    import app.heartbeat as module

    assert_engine_is_pure(module, also_ban=("random",))


def test_today_s_ledger_is_42_ms_to_torque_off_and_484_mm_to_standstill():
    assert stop_latency_ms(30) == STOP_LATENCY_MS == 42
    assert DEFAULT_STOPPING_MS == 200
    today = heartbeat_response().today
    assert (today.stop_latency_ms, today.standstill_ms, today.distance_mm) == (42, 242, 484)
    # A machine already at rest gives the ledger's own distance.
    assert safety_distance_mm(42) == 84
    assert detect_ms(10, 3) == (20, 30)


def test_each_millisecond_of_window_is_two_millimetres():
    assert safety_distance_mm(stop_latency_ms(31)) - safety_distance_mm(stop_latency_ms(30)) == 2


# label -> (period, beats, window, stop latency, K*T to standstill)
ROWS = {
    "Independent, q = 0.001, periods of 5 ms and up": (5, 4, 20, 32, 464),
    "Independent, q = 0.001, period kept at 10 ms": (10, 4, 40, 52, 504),
    "Independent, q = 0.0001, periods of 5 ms and up": (5, 3, 15, 27, 454),
    "Pauses once a second, mean 2 ms": (5, 7, 35, 47, 494),
    "Pauses once a second, mean 3 ms": (2, 26, 52, 64, 528),
    # With 2 ms periods allowed the planner beats the spec's 5 ms rows.
    "Independent, q = 0.001": (2, 4, 8, 20, 440),
    "Independent, q = 0.0001": (2, 3, 6, 18, 436),
}


@pytest.mark.parametrize("label", list(ROWS))
def test_the_planner_reproduces_the_table(label):
    row = next(r for r in table() if r.label == label)
    p = row.pick
    assert (p.period_ms, p.beats, p.window_ms, p.stop_latency_ms, p.distance_mm) == ROWS[label]
    assert p.false_stops_per_year <= 1


def test_the_pause_windows_are_34_5_and_51_8_ms():
    assert round(pause_window_needed(1, 2), 1) == 34.5
    assert round(pause_window_needed(1, 3), 1) == 51.8


def test_a_30_ms_window_trips_on_pauses_10_and_1430_times_a_year():
    assert round(false_stops_pauses(30, 1, exp_tail(2)), 1) == 9.6
    assert round(false_stops_pauses(30, 1, exp_tail(3)), -1) == 1430


def test_q_of_one_percent_needs_five_beats_from_5_ms_up_and_six_at_2_ms():
    beats = {p: smallest_beats(INDEPENDENT, p, 1, q=1e-2, rate=1, tail=None) for p in PERIODS_MS}
    assert beats == {2: 6, 5: 5, 10: 5, 20: 5}


def test_under_pauses_the_period_buys_resolution_not_a_shorter_window():
    picks = plan(PAUSES, rate=1, tail=exp_tail(2))
    for p in picks:
        assert p.window_ms >= pause_window_needed(1, 2)
        assert p.window_ms - pause_window_needed(1, 2) < p.period_ms


def test_more_beats_never_raise_false_stops_and_a_longer_window_never_shortens_distance():
    for p in PERIODS_MS:
        for q in (1e-2, 1e-3, 1e-4):
            fs = [false_stops_indep(p, n, q) for n in range(1, 10)]
            assert fs == sorted(fs, reverse=True)
        d = [safety_distance_mm(stop_latency_ms(p * n)) for n in range(1, 10)]
        assert d == sorted(d)
    tail = exp_tail(2)
    fs = [false_stops_pauses(w, 1, tail) for w in range(1, 80)]
    assert fs == sorted(fs, reverse=True)


def test_an_empirical_histogram_is_a_tail():
    tail = empirical_tail([(1, 90), (10, 9), (40, 1)])
    assert tail(0) == 1 and tail(5) == pytest.approx(0.1) and tail(40) == 0
    with pytest.raises(ValueError):
        empirical_tail([])


def test_fixed_mode_serves_today_s_ledger_and_the_trace_is_unchanged():
    body = heartbeat_response()
    assert body.stop_ledger == STOP_LEDGER
    trace = simulate()
    stops = [s.stop_latency_ms for s in trace if s.stop_latency_ms]
    assert body.stop_ms_by_step[-1] == max(stops) == STOP_LATENCY_MS
    assert sorted(set(stops)) == body.stop_ms_by_step


def test_planned_mode_keeps_the_cumulative_meaning_of_stop_latency():
    body = heartbeat_response(window_mode="planned", model=PAUSES, pause_mean_ms=3)
    window = body.plan[0].window_ms
    assert body.stop_ledger[0].ms == window == 52
    detect, output, safe = body.stop_ms_by_step
    assert detect == window and output == window + 2
    assert safe == stop_latency_ms(window) == 64
    assert cumulative_stop_ms(planned_ledger(30)) == [30, 32, 42]


def test_the_panel_says_which_model_and_labels_the_estimates():
    body = heartbeat_response(model=EMPIRICAL)
    assert body.model == EMPIRICAL and body.chosen.model == EMPIRICAL
    assert "estimate" in body.note


def test_the_route_answers_and_refuses_bad_input():
    client = TestClient(app)
    assert client.get("/api/heartbeat").status_code == 200
    r = client.get("/api/heartbeat?model=empirical&histogram=1:10,50:1&histogram_hours=0.01")
    assert r.json()["chosen"]["falseStopsPerYear"] == pytest.approx(
        1 / 11 * 11 / 36 * 31_536_000
    )
    assert client.get("/api/heartbeat?model=gaussian").status_code == 422
    assert client.get("/api/heartbeat?histogram=nonsense").status_code == 422
    assert client.get("/api/heartbeat?window_mode=sometimes").status_code == 422
    assert math.isfinite(client.get("/api/heartbeat?q=0.5").json()["chosen"]["falseStopsPerYear"])


def test_stopping_time_moves_the_distance_and_never_the_chosen_window():
    for model in (INDEPENDENT, PAUSES, EMPIRICAL):
        at_rest = heartbeat_response(model=model, stopping_ms=0)
        braking = heartbeat_response(model=model, stopping_ms=500)
        key = lambda e: (e.period_ms, e.beats, e.window_ms, e.stop_latency_ms)
        assert [key(e) for e in at_rest.plan] == [key(e) for e in braking.plan]
        assert [key(r.pick) for r in at_rest.table] == [key(r.pick) for r in braking.table]
        assert braking.chosen.distance_mm - at_rest.chosen.distance_mm == 1_000
    client = TestClient(app)
    assert client.get("/api/heartbeat?stopping_ms=0").json()["today"]["distanceMm"] == 84
    assert client.get("/api/heartbeat?stopping_ms=-1").status_code == 422
