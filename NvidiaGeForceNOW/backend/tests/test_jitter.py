"""The jitter buffer sized from the path (DCI-140): the closed forms, the
sizing table, the degrade window's jitter terms, the adaptive estimator and
the path trace. The test names state the claims."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app.engine import DISPLAY_US, FPS, SLACK_US, STAGES, simulate
from app.jitter import (
    FPS_HIGH,
    HOLD_FRAMES,
    LATE_TARGET,
    PATHS,
    SERIES_STEP_FRAME,
    adaptive_slack,
    degrade_window,
    expected_late,
    frame_interval_us,
    jitter_response,
    late_probability,
    lognormal_slack,
    path_trace,
    seeded_excess,
    slack_for,
    table,
)
from app.main import app
from twinkit.testing import assert_deterministic, assert_engine_is_pure


def test_the_jitter_module_is_as_pure_as_the_engine():
    import app.jitter as jitter_module

    assert_engine_is_pure(jitter_module, also_ban=("random",))


# ---- The closed forms ---------------------------------------------------------


def test_late_probability_is_one_once_the_queue_alone_passes_the_slack():
    assert late_probability(16_001, SLACK_US, 2_000) == 1.0
    assert late_probability(0, SLACK_US, 0) == 0.0
    assert late_probability(20_000, SLACK_US, 0) == 1.0


def test_sixteen_ms_at_two_ms_of_jitter_is_one_late_frame_in_24_8_seconds():
    p = late_probability(0, SLACK_US, 2_000)
    assert p == pytest.approx(3.35e-4, abs=0.005e-4)
    assert 1 / (p * FPS) == pytest.approx(24.8, abs=0.05)


# Spec table: mean jitter, late frames at today's 16 ms, slack for 1 in
# 1,000 (ms), frames at 120 fps, frames at 360 fps.
TABLE = [
    (1_000, 6.9, 1, 3),
    (2_000, 13.8, 2, 5),
    (4_000, 27.6, 4, 10),
    (6_000, 41.4, 5, 15),
]


@pytest.mark.parametrize("mean,slack_ms,f120,f360", TABLE)
def test_the_sizing_table_rows(mean, slack_ms, f120, f360):
    assert round(mean * math.log(1 / LATE_TARGET) / 1000, 1) == slack_ms
    assert slack_for(LATE_TARGET, mean, FPS)[1] == f120
    assert slack_for(LATE_TARGET, mean, FPS_HIGH)[1] == f360
    row = next(r for r in table() if r.mean_jitter_us == mean)
    assert (row.frames_120, row.frames_360) == (f120, f360)
    assert round(row.slack_exact_us / 1000, 1) == slack_ms


def test_the_table_s_late_rates_at_today_s_slack():
    rows = {r.mean_jitter_us: r for r in table()}
    assert rows[1_000].seconds_between_late_at_today / 3600 == pytest.approx(20.6, abs=0.1)
    assert rows[2_000].seconds_between_late_at_today == pytest.approx(24.8, abs=0.05)
    assert rows[4_000].late_per_second_at_today == pytest.approx(2.2, abs=0.05)
    assert rows[6_000].late_per_second_at_today == pytest.approx(8.3, abs=0.05)


@pytest.mark.parametrize("mean", [m for m, *_ in TABLE])
def test_a_faster_display_needs_more_frames_and_about_the_same_milliseconds(mean):
    us120, f120 = slack_for(LATE_TARGET, mean, FPS)
    us360, f360 = slack_for(LATE_TARGET, mean, FPS_HIGH)
    assert 2.4 <= f360 / f120 <= 3.0
    assert abs(us120 - us360) < frame_interval_us(FPS)


def test_the_slack_is_rounded_up_to_whole_frames():
    for mean in (500, 1_000, 2_000, 3_333, 6_000):
        us, frames = slack_for(LATE_TARGET, mean, FPS)
        assert us == round(frames * frame_interval_us(FPS))
        assert us >= mean * math.log(1 / LATE_TARGET) - 1
        assert (frames - 1) * frame_interval_us(FPS) < mean * math.log(1 / LATE_TARGET)


def test_a_heavier_tail_of_the_same_mean_needs_a_larger_buffer():
    for mean in (1_000, 2_000, 4_000, 6_000):
        assert lognormal_slack(LATE_TARGET, mean) > mean * math.log(1 / LATE_TARGET)


# ---- Jitter and queueing share the slack --------------------------------------------


def test_the_degrade_window_s_jitter_terms_are_0_182_and_0_824():
    wired, wifi = degrade_window()
    assert wired.queue_waits_us[:4] == [0, 6_250, 12_500, 18_750]
    assert wired.queue_late == wifi.queue_late == 9
    assert round(wired.expected_from_jitter, 3) == 0.182
    assert round(wifi.expected_from_jitter, 3) == 0.824
    by_hand = sum(math.exp(-(16 - 6.25 * i) / 6) for i in range(3))
    assert wifi.expected_from_jitter == pytest.approx(by_hand)


def test_expected_late_counts_a_queue_late_frame_as_one():
    assert expected_late([20_000, 30_000], SLACK_US, 2_000) == 2.0


# ---- The path trace ---------------------------------------------------------------------


def test_no_path_is_the_trace_as_it_always_was():
    plain = [s.model_dump() for s in simulate()]
    jittered = path_trace("none")
    for a, b in zip(plain, jittered):
        extra = b.model_dump()
        assert extra.pop("jitter_mean_us") == 0
        assert extra.pop("jitter_buffer_us") == SLACK_US
        assert extra.pop("expected_late_frames") == 0.0
        assert a == extra
    assert len(plain) == len(jittered)


def test_busy_wifi_closes_the_round_trip_at_68_167_us():
    photon = next(s for s in path_trace("wifi-busy") if s.phase == "photon")
    assert photon.round_trip_us == 42_500 + (41_667 - 16_000) == 68_167
    assert photon.display_us == DISPLAY_US + 25_667
    assert photon.jitter_buffer_us == 41_667


def test_a_clean_wired_path_costs_two_thirds_of_a_millisecond():
    photon = next(s for s in path_trace("wired") if s.phase == "photon")
    assert photon.round_trip_us == 43_167


@pytest.mark.parametrize("path", list(PATHS))
def test_every_path_trace_sums_exactly_and_grows_its_expectation(path):
    trace = path_trace(path)
    last = 0.0
    for s in trace:
        assert s.round_trip_us == sum(getattr(s, f"{k}_us") for k in STAGES)
        assert s.expected_late_frames >= last
        last = s.expected_late_frames
    assert_deterministic(lambda: path_trace(path))


def test_a_bigger_buffer_absorbs_queueing_too():
    late = {p: path_trace(p)[-1].frames_past_deadline for p in PATHS}
    assert late["wifi-busy"] < late["wired"] <= late["none"]


# ---- The adaptive buffer ------------------------------------------------------------------


def test_the_adaptive_buffer_grows_to_five_frames_and_holds():
    series = seeded_excess()
    sized = [frames for _, frames in adaptive_slack(series, start_estimate_us=2_000)]
    assert max(sized[:SERIES_STEP_FRAME]) <= 3
    reached = next(i for i, f in enumerate(sized) if f >= 5)
    assert reached - SERIES_STEP_FRAME <= FPS  # within a second of the step
    # Once grown, it never drops below what the path needs, and it never
    # shrinks sooner than a hold time after it last grew.
    after = sized[reached:]
    assert min(after) >= 5
    for i in range(1, len(sized)):
        if sized[i] < sized[i - 1]:
            assert all(sized[j] <= sized[i - 1] for j in range(max(0, i - HOLD_FRAMES), i))
            assert sized[i - 1] - sized[i] == 1


def test_a_single_spike_grows_the_buffer_and_it_shrinks_only_after_the_hold():
    series = [2_000.0] * 200 + [200_000.0] + [2_000.0] * 2_000
    sized = [f for _, f in adaptive_slack(series, start_estimate_us=2_000)]
    peak_at = sized.index(max(sized))
    assert max(sized) > 2
    first_drop = next(i for i in range(peak_at, len(sized)) if sized[i] < sized[peak_at])
    assert first_drop - peak_at >= HOLD_FRAMES - 1


def test_the_seeded_series_is_deterministic():
    assert seeded_excess() == seeded_excess()


# ---- The route --------------------------------------------------------------------------------


def test_the_route_serves_each_path_and_refuses_an_unknown_one():
    client = TestClient(app)
    for path in PATHS:
        body = client.get(f"/api/jitter?path={path}").json()
        assert body["path"] == path
        assert body["arithmetic"]["slackUs"] == body["trace"][-1]["jitterBufferUs"]
    assert client.get("/api/jitter?path=dial-up").status_code == 404


def test_the_stream_route_is_untouched_by_the_jitter_module():
    client = TestClient(app)
    stream = client.get("/api/stream").json()
    assert stream["arithmetic"]["slackUs"] == SLACK_US
    assert "jitterMeanUs" not in stream["trace"][0]


def test_every_jitter_figure_is_labelled_an_estimate():
    body = jitter_response("wifi-busy")
    assert "estimate" in body.note
    for p in body.paths:
        if p.mean_jitter_us:
            assert "estimate" in p.basis and "estimate" in p.name
