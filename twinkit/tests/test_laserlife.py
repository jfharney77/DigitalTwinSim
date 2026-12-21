"""DCI-348: ``twinkit.laserlife``, a transmit laser's wear read from its
module's diagnostics.

Two implementations are compared. ``twinkit/laserlife.py`` uses closed forms
and an orthogonal-polynomial quadratic fit. ``tools/fabric_laser_tables.py``
imports nothing from twinkit: bisection, a finite difference and 3 x 3 normal
equations. The randomness (seeds 3480 and 348) lives in the tool and in this
file, never in the module. Tolerances are stated where they are used; the
simulation rows are compared with the catalog spec's scratch figures inside
the binomial noise of their own counts, and the test prints what it got.
"""

from __future__ import annotations

import importlib.util
import math
import random
from pathlib import Path

import pytest

import twinkit.laserlife as ll
from twinkit.testing import assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "fabric_laser_tables.py"
_spec = importlib.util.spec_from_file_location("fabric_laser_tables", SCRIPT)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


def test_the_module_is_pure_and_the_tool_shares_nothing_with_it():
    assert_engine_is_pure(ll, also_ban=("random",))
    source = SCRIPT.read_text(encoding="utf-8")
    assert "twinkit" not in source.split('"""', 2)[2]
    assert "import app" not in source and "from app" not in source and "sys.path" not in source


# --- Identities ----------------------------------------------------------------

# The spec's table. Its 55 C entry reads 1.25; exp(0.2189) is 1.2447.
SPEC_AF = {40: 0.63, 50: 1.00, 55: 1.25, 60: 1.54, 65: 1.89, 70: 2.31}
REAL_AF = {40: 0.63, 50: 1.00, 55: 1.24, 60: 1.54, 65: 1.89, 70: 2.31}


def test_the_acceleration_table_and_the_one_entry_the_spec_rounded_up():
    for temp, want in REAL_AF.items():
        assert round(ll.af(temp), 2) == want
        assert ll.af(temp) == pytest.approx(tool.arrhenius(temp), rel=1e-9)
    wrong = [t for t in SPEC_AF if round(ll.af(t), 2) != SPEC_AF[t]]
    assert wrong == [55] and ll.af(55) == pytest.approx(1.2447, abs=5e-5)
    assert ll.af(65) / ll.af(55) == pytest.approx(1.52, abs=0.005)


def test_equivalent_hours_accumulate_at_each_interval_s_own_factor():
    times = [0.0, 24.0, 48.0, 72.0]
    assert ll.t_eq(times, [50.0] * 4) == pytest.approx(times)
    hot = ll.t_eq(times, [50.0, 65.0, 65.0, 50.0], start_h=100.0)
    assert hot == pytest.approx([100.0, 100.0 + 24 * ll.af(65), 100.0 + 48 * ll.af(65),
                                 124.0 + 48 * ll.af(65)])
    with pytest.raises(ValueError):
        ll.t_eq([0.0, -1.0], [50.0, 50.0])


def test_one_db_of_light_takes_3_16_ceiling_times_on_the_square_root_law():
    """The spec writes 3.15 t_s (truncated) and 2.15 t_s after the ceiling;
    the figures are 3.157 and 2.157. On the linear law both life tests read
    for this item extrapolate with, it is 1.78 and 0.78."""
    assert ll.rise_for_optical_loss(1.0) == pytest.approx(0.8884, abs=5e-5)
    assert ll.time_ratio_to_optical_loss(1.0) == pytest.approx(3.1569, abs=5e-5)
    assert ll.time_ratio_to_optical_loss(1.0) == pytest.approx(tool.ratio_to_loss(1.0), rel=1e-9)
    assert ll.time_ratio_to_optical_loss(1.0, m=1.0) == pytest.approx(1.7768, abs=5e-5)
    assert ll.time_ratio_to_optical_loss(1.0, m=1.0) == pytest.approx(tool.ratio_to_loss(1.0, 0.5, 1.0), rel=1e-9)
    assert ll.optical_loss_db(0.3) == 0.0 and ll.optical_loss_db(0.5) == 0.0
    assert ll.optical_loss_db(ll.rise_for_optical_loss(1.0)) == pytest.approx(1.0)
    assert ll.margin_drop_db(1.0) == 2.0 and ll.margin_drop_db(1.0, "shot-limited") == 1.0


def test_the_margin_slope_after_a_five_year_ceiling_is_0_0008_db_a_day():
    days = 5 * 365.25
    slope = ll.margin_slope_at_ceiling(days)
    assert slope == pytest.approx(-0.000793, abs=5e-7)
    assert slope == pytest.approx(tool.slope_after_ceiling(days), rel=1e-5)   # forward difference
    # DCI-033's worked forecast falls 0.05 dB a day: 63 times faster, where
    # the spec says 60.
    assert 0.05 / -slope == pytest.approx(63.1, abs=0.1)
    # That is the slope AT the ceiling. Over the whole first optical dB the
    # mean is lower, because the wear law keeps slowing.
    assert tool.mean_slope_first_db(days) == pytest.approx(-0.000508, abs=5e-7)
    assert ll.margin_slope_at_ceiling(days, m=1.0) == pytest.approx(-0.001585, abs=5e-7)


def test_the_swap_threshold_of_the_spec_s_example():
    job = 1024 * 25 / 60 * 2.5
    assert job == pytest.approx(1066.67, abs=0.01)
    p = ll.swap_threshold(job, 150.0, 150.0, 1200.0, 0.05)
    assert p == pytest.approx(0.1726, abs=5e-5) and p == pytest.approx(tool.swap_p_star()[1])


# --- Temperature correction and the wear fit -------------------------------------

def test_correction_recovers_the_characteristic_temperature_and_flattens_the_swing():
    rng = random.Random(348)
    t0, i0 = 60.0, 40.0
    temps = [55.0 + 5.0 * math.sin(2 * math.pi * k / 4) + rng.uniform(-1, 1) for k in range(56)]
    bias = [i0 * math.exp((t - 50.0) / t0) * (1 + rng.gauss(0, 0.002)) for t in temps]
    fitted = ll.fit_t0(temps, bias)
    assert fitted == pytest.approx(t0, rel=0.03)
    raw = max(bias) / min(bias) - 1
    corr = [ll.correct_bias(b, t, 50.0, fitted) for b, t in zip(bias, temps)]
    assert raw > 0.15 and max(corr) / min(corr) - 1 < 0.02
    with pytest.raises(ValueError):
        ll.fit_t0(temps, [1.0 / b for b in bias])


def test_the_wear_fit_returns_the_rate_and_the_exponent_it_was_given():
    rng = random.Random(348)
    a, m = 0.5 / math.sqrt(30000.0), 0.5
    ts = [20000.0 + 24.0 * k for k in range(180)]
    ds = [a * t ** m + rng.gauss(0, 0.005) for t in ts]
    fixed = ll.fit_wear(ts, ds)
    assert not fixed.m_fitted and fixed.a == pytest.approx(a, rel=0.005)
    assert fixed.sigma == pytest.approx(0.005, rel=0.15)
    assert abs(fixed.a - a) < 4 * fixed.se_a
    free = ll.fit_wear(ts, ds, m_fixed=None, clear_of=0.025)
    assert free.m_fitted and free.m == pytest.approx(0.5, abs=0.08)
    # Nothing is clear of the noise: the exponent stays where it was put.
    quiet = ll.fit_wear(ts, [d * 0.01 for d in ds], m_fixed=None, clear_of=0.025)
    assert not quiet.m_fitted and quiet.m == 0.5
    assert ll.time_to_rise(0.5, a) == pytest.approx(30000.0)
    assert ll.p_ceiling(a, 0.0, 30000.0) == 1.0 and ll.p_ceiling(a, 0.0, 29999.0) == 0.0
    assert ll.p_ceiling(a, a * 0.01, 30000.0) == pytest.approx(0.5)
    assert ll.p_ceiling(a, a * 0.01, 25000.0) < 1e-6 < ll.p_ceiling(a, a * 0.01, 29500.0) < 0.5


# --- The curvature test: two fits of the same windows ------------------------------

def test_the_quadratic_fit_reads_back_an_exact_parabola():
    ys = [2.0 + 0.3 * x + 0.01 * x * x for x in range(-27, 1)]
    fit = ll.quadratic_fit(ys)
    assert (fit.level, fit.slope, fit.gamma) == pytest.approx((2.0, 0.3, 0.01))
    assert fit.sigma == pytest.approx(0.0, abs=1e-9)
    # ((x + 20)/50)^2 on a wear slope of 0.001 a step: 20 steps old, and it
    # reaches 0.3 at 50 sqrt(0.3) = 27.4 steps after onset.
    rapid = [1.0 + 0.001 * x + ((x + 20) / 50.0) ** 2 for x in range(-27, 1)]
    left = ll.rapid_time_to_fail(ll.quadratic_fit(rapid), wear_slope=0.001)
    assert left == pytest.approx(50 * math.sqrt(0.3) - 20, abs=1e-6)
    assert ll.rapid_time_to_fail(ll.quadratic_fit([1.0 - 0.001 * x * x for x in range(28)])) is None


def test_both_implementations_give_the_same_statistic_on_every_window():
    lanes = tool.rapid_lanes()
    worst = 0.0
    for lane in lanes[:12] + lanes[400:412]:
        for sigma, window in ((0.005, 28), (0.02, 21)):
            ys = tool.rapid_series(lane, sigma)
            ours = ll.curvature_series(ys, window)
            theirs = tool.z_series(ys, window)
            assert len(ours) == len(theirs) == len(ys) - window + 1
            for a, b in zip(ours, theirs):
                worst = max(worst, abs(a - b))
                assert a == pytest.approx(b, rel=1e-6, abs=1e-6)
            assert ll.curvature_z(ys[:window]) == pytest.approx(theirs[0], rel=1e-6, abs=1e-6)
    print(f"\nlargest difference between the two curvature statistics: {worst:.2e}")


def test_flag_runs_are_counted_once_each():
    zs = [0, 6, 6, 6, 6, 0, 6, 6, 0, 6, 6, 6]
    assert ll.first_flag(zs, 5.0, 3) == 3 and ll.flag_episodes(zs, 5.0, 3) == 2
    assert ll.first_flag(zs, 5.0, 5) is None and ll.flag_episodes(zs, 5.0, 5) == 0
    assert tool.scan([float(v) for v in zs], 5.0, 3) == ([3, 11], 2)


# --- Simulation one: the detector (seed 3480) ----------------------------------------

# The catalog spec's scratch table: (window, z, K, sigma) -> caught, missed,
# median warning days, false alarms per 1,000 lane-years (None: "none in 400").
SPEC_RAPID = {
    (21, 4.0, 1, 0.005): (310, 88, 28, 98.0),
    (28, 4.0, 3, 0.005): (308, 90, 31, 10.0),
    (28, 5.0, 3, 0.005): (283, 117, 26, None),
    (28, 4.0, 3, 0.02): (88, 309, 10, 2.5),
    (28, 5.0, 3, 0.02): (33, 365, 7, None),
}
# What seed 3480 gives here, with the scoring rule written in the tool.
REAL_RAPID = {
    (21, 4.0, 1, 0.005): (275, 125, 30, 44),
    (28, 4.0, 3, 0.005): (311, 89, 31, 1),
    (28, 5.0, 3, 0.005): (265, 135, 27, 0),
    (28, 4.0, 3, 0.02): (91, 309, 9, 1),
    (28, 5.0, 3, 0.02): (50, 350, 7, 0),
}


@pytest.fixture(scope="module")
def rapid_rows():
    return {(r["window"], r["z"], r["k"], r["sigma"]): r for r in tool.rapid_table()}


def test_the_detector_table_reproduces_and_sits_beside_the_spec_s(rapid_rows):
    print()
    for key, row in rapid_rows.items():
        caught, missed, median, alarms = REAL_RAPID[key]
        print(f"{key}: caught {row['caught']}/400, missed {row['missed']}, warning "
              f"{row['p10']:.0f}/{row['p50']:.0f}/{row['p90']:.0f} d, false alarms {row['false_alarms']} "
              f"({row['false_per_1000_lane_years']:.1f} per 1,000 lane-years); spec {SPEC_RAPID[key]}")
        assert (row["caught"], row["missed"], round(row["p50"]), row["false_alarms"]) == \
            (caught, missed, median, alarms)
        assert row["caught"] + row["missed"] + row["unscored"] == 400
        # Against the spec: a count of n in 400 has binomial sd sqrt(n(400-n)/400),
        # at most 10. The spec's own script is not in the repo and its scoring
        # of early and late lanes is unknown, so the band is four of those.
        spec_caught, _, spec_median, _ = SPEC_RAPID[key]
        assert abs(row["caught"] - spec_caught) <= 40
        assert abs(row["p50"] - spec_median) <= 5
    # The order the spec argues from survives: sigma matters more than tuning.
    assert rapid_rows[(28, 5.0, 3, 0.02)]["caught"] < rapid_rows[(28, 4.0, 3, 0.02)]["caught"] \
        < rapid_rows[(28, 5.0, 3, 0.005)]["caught"] < rapid_rows[(28, 4.0, 3, 0.005)]["caught"]
    # One day in a row alarms on noise; three in a row does not.
    assert rapid_rows[(21, 4.0, 1, 0.005)]["false_alarms"] > 20 * max(
        1, rapid_rows[(28, 4.0, 3, 0.005)]["false_alarms"])


def test_the_default_rule_meets_the_acceptance_figures_on_the_shared_module():
    """Acceptance: with sigma 0.5 % the 28-day, z = 5, K = 3 rule catches at
    least 65 % of the seeded rapid lanes, with a median warning of at least
    20 days and no more than 2.5 false alarms per 1,000 lane-years. Run
    through ``twinkit.laserlife``, lane by lane, on the tool's series."""
    lanes = tool.rapid_lanes()
    caught, warnings, alarms = 0, [], 0
    for lane in lanes:
        zs = ll.curvature_series(tool.rapid_series(lane, 0.005), 28)
        if not lane["defective"]:
            alarms += ll.flag_episodes(zs, 5.0, 3)
            continue
        # No run completes before an onset on this seed (the tool's "early"
        # column is 0), so the first flag is the catch.
        first = ll.first_flag(zs, 5.0, 3)
        if first is not None:
            assert first + 27 >= lane["onset"]
            caught += 1
            warnings.append(lane["fail_day"] - (first + 27))
    warnings.sort()
    median = warnings[len(warnings) // 2]
    rate = 1000.0 * alarms / (400 * 365 / 365.25)
    print(f"\ndefault rule on twinkit.laserlife: caught {caught}/400 ({caught / 4:.2f} %), "
          f"median warning {median:.1f} d, false alarms {alarms} ({rate:.1f} per 1,000 lane-years)")
    assert caught == REAL_RAPID[(28, 5.0, 3, 0.005)][0]
    assert caught / 400 >= 0.65 and median >= 20.0 and rate <= 2.5


# --- Simulation two: the fleet (seed 348) -----------------------------------------------

SPEC_FLEET = {1.5: (27, 3), 3.0: (215, 10), 4.0: (470, 26)}
REAL_FLEET = {1.5: (21, 4), 3.0: (213, 22), 4.0: (466, 31)}


@pytest.fixture(scope="module")
def fleet():
    return tool.fleet()


def test_the_fleet_counts_sit_inside_the_lognormal_s_own_noise(fleet):
    print()
    for age, (past, soon) in REAL_FLEET.items():
        got, want = tool.fleet_counts(fleet, age), tool.fleet_expected(age)
        print(f"{age} y: past {got['past']} (expected {want['past']:.1f}, spec {SPEC_FLEET[age][0]}), "
              f"next 30 d {got['soon']} (spec {SPEC_FLEET[age][1]}), hot share of past "
              f"{got['past_hot']}/{got['past']} (expected {want['hot_share']:.2f})")
        assert (got["past"], got["soon"]) == (past, soon)
        sd = math.sqrt(want["past"])                       # Poisson
        assert abs(got["past"] - want["past"]) <= 3 * sd
        assert abs(SPEC_FLEET[age][0] - want["past"]) <= 3 * sd
        assert got["sudden_30d"] == pytest.approx(3.36, abs=0.005)
    # The hot quarter carries about half the lanes past the ceiling at year 3.
    assert tool.fleet_expected(3.0)["hot_share"] == pytest.approx(0.52, abs=0.01)
    # On the one DFB life test read for this item the fleet is nowhere near it.
    assert tool.fleet_expected(4.0, median_y=47.5, log_sd=0.4)["past"] < 0.01


REAL_FLAGS = {
    (3.0, 90, 0.005, 0.05): (23, 22, 1, 0), (3.0, 90, 0.005, 0.3): (20, 19, 1, 3),
    (3.0, 90, 0.02, 0.05): (34, 21, 13, 1), (3.0, 90, 0.02, 0.3): (22, 18, 4, 4),
    (4.0, 180, 0.005, 0.05): (32, 31, 1, 0), (4.0, 180, 0.005, 0.3): (30, 30, 0, 1),
    (4.0, 180, 0.02, 0.05): (43, 31, 12, 0), (4.0, 180, 0.02, 0.3): (30, 27, 3, 4),
}


def test_reaching_the_ceiling_is_predicted_by_both_implementations_alike(fleet):
    """The tool's flag table, and the same decision recomputed lane by lane
    with ``fit_wear`` and ``p_ceiling``. The two must agree on every lane."""
    print()
    for (age, hist, sigma, p_star), want in REAL_FLAGS.items():
        row = tool.fleet_flags(fleet, age, hist, sigma, p_star)
        print(f"{age} y, {hist} d, sigma {sigma}, p* {p_star}: flag {row['flag']}, TP {row['tp']}, "
              f"FP {row['fp']}, missed {row['missed']}")
        assert (row["flag"], row["tp"], row["fp"], row["missed"]) == want
        assert row["tp"] + row["missed"] == REAL_FLEET[age][1]
        ours = 0
        for lane in tool.candidates(fleet, age):
            ts, ds = tool.history(lane, age, hist, sigma)
            fit = ll.fit_wear(ts, ds)                      # time in days, m = 0.5
            p = ll.p_ceiling(fit.a, fit.se_a, age * 365.25 + 30.0)
            assert p == pytest.approx(tool.p_reach(ts, ds, age * 365.25 + 30.0), rel=1e-6, abs=1e-9)
            ours += p > p_star
        assert ours == row["flag"]
    # With a steady reading almost every lane about to reach the ceiling is
    # flagged; noise four times larger costs false flags at the low threshold.
    assert REAL_FLAGS[(4.0, 180, 0.005, 0.05)][3] == 0
    assert REAL_FLAGS[(4.0, 180, 0.02, 0.05)][2] > 5 * max(1, REAL_FLAGS[(4.0, 180, 0.005, 0.05)][2])
