"""DCI-099: the anomaly detector on seeded Gaussian noise.

The noise generator's statistics, the threshold detector's false-alarm rate
against the exact Gaussian tail, the pinned CUSUM/EWMA calibration against
simulation, detection times on a 1.2 sigma/day drift, and the engine's
gaussian mode end to end. The timetable mode stays byte-identical (the
golden digests pin that).
"""

from __future__ import annotations

import math

import pytest

from app import detect
from app.constants import value as C
from app.detector_tables import CUSUM_TABLE, EWMA_TABLE
from app.engine import simulate
from app.models import DataConfig, Scenario, SimEvent
from app.presets import CONFIG_PRESETS, CONSOLE_NOISY, GUIDED_SCENARIOS, NOISY_SEED
from twinkit.testing import assert_engine_is_pure

GUIDED = {g.id: g for g in GUIDED_SCENARIOS}
DRIFT_PER_H = 1.2 / 24.0


def test_detect_module_is_pure():
    assert_engine_is_pure(detect)


def test_hash_noise_is_unit_white_noise():
    n = 1_000_000
    s = s2 = lag = 0.0
    prev = detect.gauss(0, 0, 7)
    s, s2 = prev, prev * prev
    for t in range(1, n):
        x = detect.gauss(t, 0, 7)
        s += x
        s2 += x * x
        lag += x * prev
        prev = x
    mean = s / n
    var = s2 / n - mean * mean
    assert abs(mean) < 0.01
    assert abs(var - 1.0) < 0.01
    assert abs(lag / (n - 1) / var) < 0.005


def test_noise_is_a_pure_function_of_hour_channel_and_seed():
    a = [detect.gauss(t, 1, 3) for t in range(50)]
    assert a == [detect.gauss(t, 1, 3) for t in range(50)]
    assert a != [detect.gauss(t, 1, 4) for t in range(50)]
    assert a != [detect.gauss(t, 2, 3) for t in range(50)]


def test_inverse_normal_inverts_the_cdf():
    for u in (1e-9, 0.001, 0.02, 0.3, 0.5, 0.77, 0.98, 0.999999):
        assert abs(detect.phi_cdf(detect.inv_norm(u)) - u) < 1e-12 * max(1.0, 1 / u)


@pytest.mark.parametrize("k,p", [(1.5, 0.134), (2.0, 0.0455), (3.0, 0.0027), (4.0, 6.3e-5)])
def test_the_tail_is_the_specs_table(k, p):
    assert detect.tail_p(k) == pytest.approx(p, rel=0.01)


def test_threshold_false_alarm_rate_matches_the_tail_at_k3():
    n = 400_000
    xs = [detect.gauss(t, 5, 11) for t in range(n)]
    flags = len(detect.run("threshold", xs, 3.0))
    p = detect.tail_p(3.0)
    assert flags == pytest.approx(n * p * (1 - p), rel=0.10)


@pytest.mark.parametrize("det,k", [("cusum", 2.0), ("cusum", 3.0), ("ewma", 2.0), ("ewma", 3.0)])
def test_calibrated_detectors_false_alarm_at_the_thresholds_rate(det, k):
    """ARL0 by simulation with the engine's generator matches the table
    within 10 % (2,000 runs here; the tool script runs 10,000)."""
    lim = detect.limit_for(det, k)
    runs, total, t = 2000 if k == 2.0 else 600, 0, 0
    for r in range(runs):
        state = detect.initial_state(det)
        while True:
            state, _, fired = detect.step(det, state, detect.gauss(t, r % 101, 99), lim)
            t += 1
            total += 1
            if fired:
                break
    assert total / runs == pytest.approx(detect.arl0_for_k(k), rel=0.10)


def test_tables_are_monotone_and_reach_the_knobs_range():
    for table in (CUSUM_TABLE, EWMA_TABLE):
        params = [p for p, _ in table]
        arls = [a for _, a in table]
        assert params == sorted(params) and arls == sorted(arls)
    # k = 6 needs ARL0 ~ 5e8 h: the CUSUM table covers it without extrapolating.
    assert CUSUM_TABLE[-1][1] > detect.arl0_for_k(6.0)
    assert CUSUM_TABLE[0][1] < detect.arl0_for_k(1.0)
    # The spec's simulated calibration (h 7.93 at ARL0 ~370 h) within 2 %.
    assert detect.limit_for("cusum", 3.0) == pytest.approx(7.93, rel=0.02)


def _time_to_detect(det: str, k: float, seeds: range, warm: int = 48) -> list[int]:
    lim = detect.limit_for(det, k)
    out = []
    for s in seeds:
        state = detect.initial_state(det)
        t = 0
        while True:
            x = detect.gauss(t, 0, s) + DRIFT_PER_H * max(0, t - warm)
            state, _, fired = detect.step(det, state, x, lim)
            if fired and t >= warm:
                out.append(t - warm)
                break
            t += 1
    return out


def test_detection_times_on_a_slow_drift_at_k3():
    seeds = range(1000, 1600)
    thr = _time_to_detect("threshold", 3.0, seeds)
    cus = _time_to_detect("cusum", 3.0, seeds)
    ewm = _time_to_detect("ewma", 3.0, seeds)
    mean = lambda xs: sum(xs) / len(xs)  # noqa: E731
    # The spec's table: threshold 30.4 h; CUSUM 20.6 h; EWMA 20.2 h. Not 61 h.
    assert mean(thr) == pytest.approx(30.0, rel=0.15)
    # Equal ARL0, at least 25 % sooner on the same seeded runs.
    assert mean(cus) <= 0.75 * mean(thr)
    assert mean(ewm) <= 0.75 * mean(thr)


def _console(**update) -> Scenario:
    g = GUIDED["tune-the-detector"].scenario
    return g.model_copy(update={"config": g.config.model_copy(update=update)})


def test_guided_drifts_at_k3_over_many_draws():
    """The engine itself, three planted drifts, 60 seeds: threshold MTTD
    within 15 % of 30 h; CUSUM at least 25 % sooner."""
    thr, cus = [], []
    for seed in range(60):
        thr.append(simulate(_console(noise_mode="gaussian", noise_seed=seed))[2].mttd_h)
        cus.append(simulate(_console(noise_mode="gaussian", noise_seed=seed, detector="cusum"))[2].mttd_h)
    mt, mc = sum(thr) / len(thr), sum(cus) / len(cus)
    assert mt == pytest.approx(30.0, rel=0.15)
    assert mc <= 0.75 * mt


@pytest.mark.parametrize("k", [2.0, 3.0, 4.0])
def test_benign_flags_on_a_long_in_control_run_match_the_tail(k):
    scenario = Scenario(
        config=DataConfig(product="cloudiq", anomaly_k=k, noise_mode="gaussian", noise_seed=3),
        duration_h=2160,
    )
    last = simulate(scenario)[0][-1]
    n = 3 * 2161                       # three watched metrics
    p = detect.tail_p(k)
    expected = n * p
    half = 1.96 * math.sqrt(n * p * (1 - p))
    assert expected - half - 1 <= last.false_positives_cum <= expected + half + 1, (
        k, last.false_positives_cum, expected)
    assert last.true_positives_cum == 0


def test_timetable_mode_carries_no_detector_series_on_the_wire():
    trace, _, _ = simulate(GUIDED["tune-the-detector"].scenario)
    dumped = trace[0].model_dump(by_alias=True)
    assert "metricValue" not in dumped and "detectorLimit" not in dumped
    cfg = DataConfig().model_dump(by_alias=True)
    assert "noiseMode" not in cfg and "detector" not in cfg and "noiseSeed" not in cfg
    # ...and a non-default value does go on the wire and round-trips.
    noisy = CONSOLE_NOISY.model_dump(by_alias=True)
    assert noisy["noiseMode"] == "gaussian" and noisy["noiseSeed"] == NOISY_SEED
    assert DataConfig.model_validate(noisy) == CONSOLE_NOISY


def test_gaussian_mode_series_are_on_the_wire():
    trace, _, _ = simulate(GUIDED["same-alarms-sooner"].scenario)
    dumped = trace[5].model_dump(by_alias=True)
    assert set(dumped["metricValue"]) == {"capacity", "gray", "fan"}
    assert dumped["detectorLimit"] == pytest.approx(8.0104, abs=1e-3)


def test_same_alarms_sooner_narration_is_the_engine():
    g = GUIDED["same-alarms-sooner"]
    cus = simulate(g.scenario)[0][-1]
    thr = simulate(g.scenario.model_copy(update={"config": CONSOLE_NOISY}))[0][-1]
    assert (thr.mttd_h, thr.false_positives_cum, thr.recall_pct) == (29.3, 0, 100.0)
    assert (cus.mttd_h, cus.false_positives_cum, cus.recall_pct) == (21.7, 0, 100.0)
    text = g.narration[0]
    for quote in ("29.3", "21.7", "8.01", "370"):
        assert quote in text, quote
    assert round(detect.limit_for("cusum", 3.0), 2) == 8.01
    assert round(detect.arl0_for_k(3.0)) == 370
    presets = {p.id: p for p in CONFIG_PRESETS}
    assert presets["console-noisy"].compare_preset_id == "console-cusum"
    assert presets["console-cusum"].config == g.scenario.config


def test_drift_rate_is_the_constant():
    assert C("issue_signal_sigma") == 1.2
    assert DRIFT_PER_H == pytest.approx(C("issue_signal_sigma") / 24.0)
