"""The rate controller on a path that changes (DCI-308): the frame loop
against the engine's queue, the onset's closed form against the loop, the
step bound and its margin, and the route. The test names state the claims.

``test_ratecontrol_tool.py`` holds the same module to a second,
independently written implementation under ``tools/``.
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app.engine import (
    BITRATE_4K,
    BITRATE_ADAPTED,
    CAPACITY_DEGRADED,
    CAPACITY_GOOD,
    FPS,
    REACTION_FRAMES,
    SLACK_US,
    arithmetic,
    frame_bits,
    run_queue,
    simulate,
)
from app.main import app
from app.ratecontrol import (
    BACKOFF_PCT,
    BOUND_RULE,
    DWELL_US,
    FEEDBACK_LAG_US,
    LAGS_US,
    MARGIN_PCT,
    POLICIES,
    SPEC_RULE,
    THRESHOLD_US,
    bound_ppm,
    climb_rows,
    dwell_frames,
    expand,
    false_alarm_rows,
    frontier,
    gaussian_jitter,
    ladder_run,
    lag_frames,
    margin_rows,
    markov_path,
    onset_late_frames,
    onset_rows,
    probe_cost,
    ratecontrol_response,
    recovery_rows,
    run_controller,
    run_policy,
    safe_margin,
    sweep,
    twin_today,
)
from twinkit.testing import assert_engine_is_pure

BAD = [CAPACITY_DEGRADED]
POLICY = {p.id: p for p in POLICIES}


def test_the_module_is_as_pure_as_the_engine():
    import app.ratecontrol as module

    assert_engine_is_pure(module, also_ban=("random",))


# ---- The frame loop is the engine's queue ----------------------------------------


def test_the_twins_script_is_9_late_in_12_and_38_in_all():
    t = twin_today()
    assert (t.reaction_frames, t.late_before_reacting, t.late) == (12, 9, 38)
    assert t.peak_us == 75_000
    # The trace's own counters, so this module cannot drift from it.
    trace = {s.phase: s for s in simulate()}
    assert trace["degrade"].frames_past_deadline == t.late_before_reacting
    assert trace["adapt"].frames_past_deadline == t.late


def test_the_script_is_this_controller_with_a_75_ms_feedback_lag():
    t = twin_today()
    assert (t.equivalent_lag_frames, t.equivalent_lag_us) == (9, 75_000)
    assert t.late_at_equivalent_lag == 38


def test_with_no_report_in_time_the_loop_counts_what_run_queue_counts():
    # A lag longer than the run: the controller never acts, and the loop is
    # the engine's queue, late frame for late frame.
    for rate, cap in ((BITRATE_4K, CAPACITY_DEGRADED), (BITRATE_ADAPTED, CAPACITY_DEGRADED),
                      (BITRATE_4K, 30_000_000)):
        ours = run_controller([cap] * 240, rate, lag=10_000, dwell=10_002, kind="none")
        engine = run_queue([frame_bits(rate, FPS)] * 240, cap)
        assert ours["late"] == engine["late"]
        assert ours["rates"] == [rate] * 240


# ---- The onset ------------------------------------------------------------------------


# The catalog spec's table: threshold, back-off, late frames.
SPEC_ONSET = [(8_000, 75, 10), (8_000, 90, 21), (8_000, 60, 7), (16_000, 75, 14)]


def test_the_onset_table_is_the_specs_10_21_7_14():
    rows = onset_rows()
    assert [(r.threshold_us, r.backoff_pct, r.late) for r in rows] == SPEC_ONSET
    assert all(r.late == r.late_simulated for r in rows)


def test_detecting_at_8_ms_is_two_late_rising_and_eight_draining_with_a_31_25_ms_peak():
    c = onset_late_frames(BITRATE_4K, CAPACITY_DEGRADED, 8_000, 2, 75)
    assert (c["first_over"], c["last_old"]) == (2, 4)
    assert (c["rising"], c["draining"], c["late"]) == (2, 8, 10)
    assert c["peak_us"] == 31_250
    assert c["new_rate_bps"] == BITRATE_ADAPTED  # the trace's own 18 Mbit/s


@pytest.mark.parametrize("threshold", [4_000, 8_000, 16_000])
@pytest.mark.parametrize("lag", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("pct", [60, 75, 90])
def test_the_closed_form_is_the_frame_loop(threshold, lag, pct):
    closed = onset_late_frames(BITRATE_4K, CAPACITY_DEGRADED, threshold, lag, pct)
    sim = run_controller(BAD * 900, BITRATE_4K, threshold_us=threshold, backoff_pct=pct,
                         lag=lag, dwell=dwell_frames(DWELL_US, lag), kind="none")
    assert sim["late"] == closed["late"]
    assert sim["peak_us"] == closed["peak_us"]
    assert sim["events"] == [(closed["last_old"], "backoff", closed["new_rate_bps"])]


@pytest.mark.parametrize("rate,cap", [(42_000_000, 30_000_000), (36_000_000, 20_000_000),
                                      (25_000_000, 24_000_000), (42_000_000, 18_500_000)])
def test_the_closed_form_holds_off_the_twins_two_rates(rate, cap):
    for lag in (1, 2, 4, 5):
        closed = onset_late_frames(rate, cap, THRESHOLD_US, lag, BACKOFF_PCT)
        sim = run_controller([cap] * 2400, rate, lag=lag, dwell=dwell_frames(DWELL_US, lag),
                             kind="none")
        assert sim["late"] == closed["late"]


def test_the_continuous_estimate_undercounts_the_onset():
    # q_peak = theta + (r/C - 1) D = 23 ms and about 4.5 frames; whole frames
    # make it 31.25 ms and 10.
    peak = THRESHOLD_US + (BITRATE_4K / CAPACITY_DEGRADED - 1) * FEEDBACK_LAG_US
    assert peak == pytest.approx(23_000)
    drain_per_frame = (1 - BACKOFF_PCT / 100) * 1e6 / FPS
    growth_per_frame = (BITRATE_4K / CAPACITY_DEGRADED - 1) * 1e6 / FPS
    late = (peak - SLACK_US) / growth_per_frame + (peak - SLACK_US) / drain_per_frame
    assert late == pytest.approx(4.48, abs=0.01)
    assert onset_rows()[0].late == 10


# ---- False alarms ------------------------------------------------------------------------


def test_8_ms_is_one_false_alarm_in_about_263_seconds_under_gaussian_jitter():
    rows = {r.threshold_us: r for r in false_alarm_rows()}
    assert rows[4_000].gaussian_per_second == pytest.approx(2.73, abs=0.005)
    assert rows[6_000].gaussian_per_second == pytest.approx(0.162, abs=0.0005)
    assert 1 / rows[8_000].gaussian_per_second == pytest.approx(263, abs=0.5)
    assert 1 / rows[10_000].gaussian_per_second / 3600 == pytest.approx(8.1, abs=0.05)


def test_the_same_2_ms_as_an_exponential_tail_fires_twice_a_second_at_8_ms():
    # jitter.py reads 2 ms as the mean of an exponential tail. On that
    # reading one report over 8 ms is no evidence of a drop.
    row = next(r for r in false_alarm_rows() if r.threshold_us == 8_000)
    assert row.exponential_per_second == pytest.approx(120 * math.exp(-4))
    assert row.exponential_per_second == pytest.approx(2.2, abs=0.005)
    assert 1 / row.exponential_three_in_a_row_per_second / 60 == pytest.approx(22.6, abs=0.1)


def test_the_seeded_jitter_has_the_stated_spread_and_repeats():
    a = gaussian_jitter(14_400)
    assert a == gaussian_jitter(14_400)
    mean = sum(a) / len(a)
    sd = math.sqrt(sum((x - mean) ** 2 for x in a) / len(a))
    assert abs(mean) < 60
    assert sd == pytest.approx(2_000, rel=0.03)


# ---- The climb -----------------------------------------------------------------------------


def test_the_bound_is_slack_less_threshold_over_lag_plus_two_frames():
    assert bound_ppm(8_000, 2) == 240_000
    assert bound_ppm(8_000, 5) == 137_142
    assert bound_ppm(16_000, 2) == 0  # a threshold at the slack leaves nothing to climb with
    rows = {r.feedback_lag_us: r for r in margin_rows()}
    assert rows[20_000].spec_bound_ppm == 400_000  # the catalog spec's 0.4
    assert all(r.bound_ppm < r.spec_bound_ppm for r in rows.values())


def test_the_default_margin_is_under_the_proved_margin_at_every_lag():
    rows = margin_rows()
    assert [r.lag_frames for r in rows] == [1, 2, 4, 5]
    assert [r.dwell_frames for r in rows] == [12, 12, 12, 13]
    assert [round(r.safe_margin, 3) for r in rows] == [0.903, 0.866, 0.760, 0.725]
    assert all(MARGIN_PCT / 100 < r.safe_margin for r in rows)


def test_the_bounded_climb_makes_no_late_frame_from_any_start_at_any_lag_or_capacity():
    result = sweep(BOUND_RULE, MARGIN_PCT)
    assert result.cases == 1752
    assert (result.late, result.worst) == (0, 0)


def test_where_the_margin_is_proved_no_setting_makes_a_late_frame_and_where_it_is_not_two_do():
    # Every threshold, lag and back-off the page offers. The proof does not
    # depend on the back-off; it does depend on the threshold, and at 12 ms
    # with a lag of 30 or 40 ms the proved margin is under the 0.7 used.
    from app.ratecontrol import BACKOFFS_PCT, START_RATES, THRESHOLDS_US

    unproved = {}
    for threshold in THRESHOLDS_US:
        for lag_us in LAGS_US:
            lag = lag_frames(lag_us)
            dwell = dwell_frames(DWELL_US, lag)
            late = 0
            for pct in BACKOFFS_PCT:
                for cap in range(18_000_000, 100_000_001, 2_000_000):
                    for start in START_RATES:
                        if start <= cap:
                            late += run_controller(
                                [cap] * 360, start, threshold_us=threshold,
                                backoff_pct=pct, lag=lag, dwell=dwell)["late"]
            if MARGIN_PCT / 100 <= safe_margin(threshold, lag, dwell):
                assert late == 0, (threshold, lag_us)
            else:
                unproved[threshold, lag_us] = late
    assert unproved == {
        (10_000, 30_000): 0, (10_000, 40_000): 0,
        (12_000, 30_000): 16, (12_000, 40_000): 55,
    }
    assert round(safe_margin(12_000, 5, 13), 3) == 0.483


def test_the_specs_own_bound_makes_late_frames():
    # (slack - threshold) / lag with margin 1, the same dwell and quiet test.
    result = sweep(SPEC_RULE, 100)
    assert result.cases == 1752
    assert result.late == 773
    assert result.worst == 15


@pytest.mark.parametrize("lag_us", LAGS_US)
def test_a_caught_step_peaks_inside_the_slack(lag_us):
    lag = lag_frames(lag_us)
    dwell = dwell_frames(DWELL_US, lag)
    limit = THRESHOLD_US + (lag + 2) * bound_ppm(THRESHOLD_US, lag) / FPS
    assert limit <= SLACK_US
    for cap in range(18_000_000, 60_000_001, 500_000):
        r = run_controller([cap] * 600, BITRATE_ADAPTED, lag=lag, dwell=dwell)
        assert r["peak_us"] <= SLACK_US
        assert r["late"] == 0


def test_on_the_24_mbit_path_the_climb_is_free_and_the_other_ways_back_are_not():
    rows = {(r.policy, r.feedback_lag_us): r for r in climb_rows()}
    lags = (20_000, 30_000, 40_000)
    assert [rows["hold", lag].late for lag in lags] == [0, 0, 0]
    assert [rows["bound", lag].late for lag in lags] == [0, 0, 0]
    assert [rows["ratio-1.4", lag].late for lag in lags] == [168, 324, 384]
    assert [rows["ratio-1.3", lag].late for lag in lags] == [0, 108, 170]
    assert [rows["jump-50ms", lag].late for lag in lags] == [600, 720, 748]
    assert [rows["jump-250ms", lag].late for lag in lags] == [340, 576, 682]
    assert rows["hold", 20_000].mean_rate_bps == BITRATE_ADAPTED
    assert [round(rows["bound", lag].mean_rate_bps / 1e6, 1) for lag in lags] == [22.0, 21.9, 21.8]


def test_the_catalog_specs_climb_figures_are_not_this_models():
    # Pinned beside the real ones: the spec gave 0 / 0 / 0 for a 1.4 ladder,
    # 230 to 430 for the jump back, and 21.9 and 37.0 Mbit/s. It did not say
    # what its ladder did between steps; the plain ladder here is 168 to 384.
    spec = {"ratio-1.4": (0, 0, 0), "jump": (230, 430), "ladderMbps": 21.9, "recoveredMbps": 37.0}
    rows = {(r.policy, r.feedback_lag_us): r for r in climb_rows()}
    assert tuple(rows["ratio-1.4", lag].late for lag in (20_000, 30_000, 40_000)) != spec["ratio-1.4"]
    assert rows["jump-250ms", 20_000].late > spec["jump"][0]
    assert rows["jump-50ms", 20_000].late > spec["jump"][1]
    back = {r.policy: r for r in recovery_rows()}
    assert round(back["bound"].mean_rate_bps / 1e6, 1) == 33.2
    assert round(back["ratio-1.4"].mean_rate_bps / 1e6, 1) == 37.2  # near the spec's 37.0


def test_back_on_a_good_path_the_climb_reaches_4k_in_0_6_s_with_no_late_frame():
    back = {r.policy: r for r in recovery_rows()}
    assert back["hold"].frames_to_top is None
    assert (back["bound"].frames_to_top, back["bound"].late) == (72, 0)
    assert all(r.late == 0 for r in back.values())


def test_a_false_alarm_costs_bitrate_and_no_late_frame():
    noise = [0] * 240
    noise[50] = 9_000
    r = run_policy(POLICY["bound"], [CAPACITY_GOOD] * 240, BITRATE_4K, FEEDBACK_LAG_US,
                   jitter_us=noise)
    assert r["events"][0] == (52, "backoff", 31_500_000)
    assert r["late"] == 0
    assert r["rates"][-1] == BITRATE_4K


# ---- The ladder the page draws -----------------------------------------------------------------


def test_the_ladder_run_is_ten_late_frames_all_on_the_drop():
    run = ladder_run()
    assert run.frames == 960 and run.late == 10
    assert run.late_frames == list(range(63, 73))
    assert run.changes[0].event == "start"
    assert (run.changes[1].frame, run.changes[1].rate_bps, run.changes[1].event) == (
        64, BITRATE_ADAPTED, "backoff")
    assert run.changes[-1].rate_bps == BITRATE_4K
    caps = expand([(s.frame, s.capacity_bps) for s in run.capacity], run.frames)
    assert len(caps) == 960 and caps[59] == CAPACITY_GOOD and caps[60] == CAPACITY_DEGRADED
    # While the path is bad the rate saws between 18 and 28.6 Mbit/s.
    in_bad = [c.rate_bps for c in run.changes if 70 < c.frame < 660]
    assert set(in_bad) == {18_000_000, 21_000_000, 24_500_000, 28_600_000}


# ---- The frontier and the probing comparison ------------------------------------------------------


def test_the_two_state_path_is_seeded_and_spends_about_a_fifth_of_its_time_bad():
    caps = markov_path(120 * FPS)
    assert caps == markov_path(120 * FPS)
    assert set(caps) == {CAPACITY_GOOD, CAPACITY_DEGRADED}
    assert caps[0] == CAPACITY_GOOD
    assert 0.1 < caps.count(CAPACITY_DEGRADED) / len(caps) < 0.45


def test_the_frontier_keeps_only_points_nothing_beats_on_both_counts():
    points = frontier()
    assert len(points) == 48
    kept = [p for p in points if p.pareto]
    assert 3 <= len(kept) < len(points)
    for p in kept:
        assert not any(
            q.late_per_minute < p.late_per_minute and q.mean_rate_bps > p.mean_rate_bps
            for q in points
        )
    default = next(p for p in points if (p.threshold_us, p.backoff_pct, p.margin_pct,
                                         p.dwell_us) == (8_000, 75, 70, 100_000))
    assert default.pareto
    assert default.late_per_minute == 28.5
    assert round(default.mean_rate_bps / 1e6, 1) == 35.3
    # A gentler back-off always costs late frames on this path.
    by_backoff = {p.backoff_pct: p for p in points
                  if (p.threshold_us, p.margin_pct, p.dwell_us) == (8_000, 70, 100_000)}
    assert by_backoff[60].late_per_minute < by_backoff[75].late_per_minute < by_backoff[90].late_per_minute


def test_probing_on_a_timer_costs_about_six_times_the_climb_at_the_stated_weight():
    p = probe_cost(10)
    assert p.period_s == pytest.approx(math.sqrt(5), abs=1e-9)
    assert p.cost_per_spell == pytest.approx(44.72, abs=0.005)
    assert p.climb_cost_per_spell == pytest.approx(7.29, abs=0.005)


# ---- The route ---------------------------------------------------------------------------------------


def test_the_route_serves_the_tables_and_leaves_the_stream_alone():
    client = TestClient(app)
    before = client.get("/api/stream").json()
    body = client.get("/api/ratecontrol").json()
    assert body["twinToday"]["late"] == 38
    assert [r["late"] for r in body["onset"]] == [10, 21, 7, 14]
    assert body["controller"]["boundPpm"] == 240_000
    assert body["controller"]["stepPpm"] == 168_000
    assert body["sweeps"][0]["late"] == 0 and body["sweeps"][1]["late"] > 0
    assert body["ladder"]["late"] == 10
    assert "estimate" in body["basis"]
    assert client.get("/api/stream").json() == before
    assert before["arithmetic"] == arithmetic().model_dump(by_alias=True)
    assert "rateControl" not in before


def test_the_note_reads_differently_at_each_end_and_the_numbers_do_not():
    client = TestClient(app)
    one = client.get("/api/ratecontrol?level=1").json()
    five = client.get("/api/ratecontrol?level=5").json()
    assert len(one["note"]) > len(five["note"])
    one.pop("note"), five.pop("note")
    assert one == five


def test_the_answer_is_built_once():
    assert ratecontrol_response() is ratecontrol_response()
