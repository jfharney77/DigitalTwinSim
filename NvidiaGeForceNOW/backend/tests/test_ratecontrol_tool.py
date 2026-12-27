"""``app/ratecontrol.py`` against the second implementation (DCI-308).

``tools/geforce_now_rate_tables.py`` imports nothing from this backend and
restates the trace's constants by hand. It is loaded by path here, and every
table the two produce is compared number for number, and the frame loop rate
for rate.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from app.engine import BITRATE_4K, BITRATE_ADAPTED, CAPACITY_DEGRADED, CAPACITY_GOOD, FPS, SLACK_US
from app.ratecontrol import (
    BACKOFF_PCT,
    DWELL_US,
    FEEDBACK_LAG_US,
    MARGIN_PCT,
    POLICIES,
    SPEC_RULE,
    THRESHOLD_US,
    bound_ppm,
    climb_rows,
    dwell_frames,
    false_alarm_rows,
    frontier,
    gaussian_jitter,
    lag_frames,
    margin_rows,
    markov_path,
    onset_late_frames,
    onset_rows,
    plain_dwell_frames,
    probe_cost,
    recovery_rows,
    run_controller,
    sweep,
    twin_today,
)
from app.scenarios import BITRATE_FLOOR

TOOL_PATH = Path(__file__).resolve().parents[3] / "tools" / "geforce_now_rate_tables.py"


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("geforce_now_rate_tables", TOOL_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_tool_shares_no_code_with_the_backend():
    source = TOOL_PATH.read_text(encoding="utf-8")
    assert "import app" not in source and "from app" not in source
    assert "NvidiaGeForceNOW/backend" not in source.split('"""')[2]


def test_the_restated_constants_are_the_engines(tool):
    assert tool.FRAMES_PER_SECOND == FPS
    assert tool.SLACK * 1_000_000 == SLACK_US
    assert (tool.RATE_4K, tool.RATE_ADAPTED, tool.RATE_FLOOR) == (
        BITRATE_4K, BITRATE_ADAPTED, BITRATE_FLOOR)
    assert (tool.PATH_GOOD, tool.PATH_BAD) == (CAPACITY_GOOD, CAPACITY_DEGRADED)
    assert (tool.THETA_US, tool.BACKOFF_PCT, tool.LAG_US, tool.DWELL_US, tool.MARGIN_PCT) == (
        THRESHOLD_US, BACKOFF_PCT, FEEDBACK_LAG_US, DWELL_US, MARGIN_PCT)


def test_both_reproduce_the_twins_9_and_38(tool):
    t, ours = tool.twin_today(), twin_today()
    assert (t["lateBeforeReacting"], t["late"]) == (ours.late_before_reacting, ours.late) == (9, 38)
    assert t["backlogLeft"] == 0


def test_the_onset_tables_agree(tool):
    theirs = tool.onset_table()
    ours = onset_rows()
    assert [(r["thetaUs"], r["backoffPct"], r["late"], r["closedForm"], r["peakUs"]) for r in theirs] == [
        (r.threshold_us, r.backoff_pct, r.late_simulated, r.late, r.peak_us) for r in ours
    ]


def test_the_closed_forms_agree_over_the_grid(tool):
    for row in tool.onset_grid():
        ours = onset_late_frames(BITRATE_4K, CAPACITY_DEGRADED, row["thetaUs"], row["lag"],
                                 row["backoffPct"])
        assert ours["late"] == row["closedForm"] == row["late"]


def test_frames_lags_and_bounds_agree(tool):
    for lag_us in range(5_000, 60_001, 2_500):
        lag = lag_frames(lag_us)
        assert lag == tool.lag_in_frames(lag_us)
        assert dwell_frames(DWELL_US, lag) == tool.dwell_in_frames(DWELL_US, lag)
        for theta in (4_000, 8_000, 12_000, 16_000):
            assert bound_ppm(theta, lag) == tool.bound_ppm(theta, lag)


def test_the_seeded_draws_agree(tool):
    assert gaussian_jitter(2_000) == tool.gaussian_jitter(2_000, 2_000)
    assert markov_path(14_400) == tool.markov_path(14_400, 20.0, 5.0)


@pytest.mark.parametrize("policy", POLICIES, ids=lambda p: p.id)
@pytest.mark.parametrize("lag_us", [10_000, 20_000, 30_000, 40_000])
def test_the_frame_loops_agree_rate_for_rate_with_jitter_on_a_changing_path(tool, policy, lag_us):
    frames = 30 * FPS
    caps = markov_path(frames, 4.0, 2.0)
    noise = gaussian_jitter(frames)
    lag = lag_frames(lag_us)
    dwell = (dwell_frames if policy.kind == "bound" else plain_dwell_frames)(policy.dwell_us, lag)
    ours = run_controller(caps, BITRATE_4K, lag=lag, dwell=dwell, kind=policy.kind,
                          step_pct=policy.step_pct, quiet=policy.quiet, jitter_us=noise)
    theirs = tool.summary(tool.stream(zip(caps, noise), BITRATE_4K, THRESHOLD_US, BACKOFF_PCT,
                                      lag, dwell, policy.kind, policy.step_pct, policy.quiet))
    assert ours["rates"] == theirs["rates"]
    assert ours["late_frames"] == theirs["lateFrames"]
    assert ours["peak_us"] == theirs["peakWaitUs"]
    assert (ours["backoffs"], ours["steps"]) == (theirs["backoffs"], theirs["steps"])


def test_the_climb_and_recovery_tables_agree(tool):
    assert [(r["policy"], r["lagUs"], r["late"], r["meanRateBps"], r["peakUs"]) for r in tool.climb_table()] == [
        (r.policy, r.feedback_lag_us, r.late, r.mean_rate_bps, r.peak_us) for r in climb_rows()
    ]
    assert [(r["policy"], r["late"], r["meanRateBps"], r["framesToTop"]) for r in tool.recovery_table()] == [
        (r.policy, r.late, r.mean_rate_bps, r.frames_to_top) for r in recovery_rows()
    ]


def test_false_alarms_margins_and_the_probe_agree(tool):
    for row in false_alarm_rows():
        assert tool.false_alarms_gaussian(row.threshold_us) == pytest.approx(row.gaussian_per_second)
        assert tool.false_alarms_exponential(row.threshold_us) == pytest.approx(row.exponential_per_second)
        assert tool.false_alarms_exponential(row.threshold_us, in_a_row=3) == pytest.approx(
            row.exponential_three_in_a_row_per_second)
    for row in margin_rows():
        assert tool.safe_margin(THRESHOLD_US, row.lag_frames, row.dwell_frames) == pytest.approx(row.safe_margin)
        assert (int(tool.SLACK * tool.MICRO) - THRESHOLD_US) * tool.MICRO // row.feedback_lag_us == row.spec_bound_ppm
    theirs, ours = tool.probe_optimum(5.0, 10, 20.0), probe_cost(10)
    assert theirs["periodS"] == pytest.approx(ours.period_s)
    assert theirs["costPerSpell"] == pytest.approx(ours.cost_per_spell)


def test_the_sweeps_agree_on_zero_and_on_the_specs_773(tool):
    theirs, ours = tool.bound_sweep(MARGIN_PCT), sweep()
    assert (theirs["cases"], theirs["late"], theirs["worst"]) == (ours.cases, ours.late, ours.worst)
    assert ours.late == 0
    theirs, ours = tool.bound_sweep(100, spec_rule=True), sweep(SPEC_RULE, 100)
    assert (theirs["cases"], theirs["late"], theirs["worst"]) == (ours.cases, ours.late, ours.worst)
    assert ours.late == 773


def test_the_largest_clean_margin_the_tool_finds_is_above_the_proved_one(tool):
    # One lag, the worst (40 ms); the tool's full table has all four.
    row = next(r for r in margin_rows() if r.feedback_lag_us == 40_000)
    largest = 0
    for pct in range(60, 101):
        if tool.bound_sweep(pct, seconds=3, lags_us=(40_000,), step_mbps=2)["late"]:
            break
        largest = pct
    assert largest == 76
    assert row.safe_margin * 100 <= largest + 1
    assert MARGIN_PCT <= largest


def test_the_frontiers_agree_point_for_point(tool):
    theirs = tool.frontier()
    ours = frontier()
    assert [(p["thetaUs"], p["backoffPct"], p["marginPct"], p["dwellUs"], p["latePerMinute"],
             p["meanRateBps"], p["backoffs"], p["pareto"]) for p in theirs] == [
        (p.threshold_us, p.backoff_pct, p.margin_pct, p.dwell_us, p.late_per_minute,
         p.mean_rate_bps, p.backoffs, p.pareto) for p in ours
    ]
