"""The capacity forecast (DCI-183). The maths is derived in
``../../spec_capacity.md``; the same numbers are recomputed by
``tools/cloudiq_capacity_tables.py``, which imports nothing from this app."""

from __future__ import annotations

import importlib.util
import math
import random
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import capacity as cap
from app.capacity_view import capacity_response
from app.leveling import leveled
from app.main import app
from twinkit.testing import assert_deterministic, assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[3] / "tools" / "cloudiq_capacity_tables.py"


def _script():
    spec = importlib.util.spec_from_file_location("cloudiq_capacity_tables", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_capacity_is_pure_and_deterministic():
    assert_engine_is_pure(cap)
    assert_deterministic(lambda: cap.make_paths.__wrapped__(3))


@pytest.mark.parametrize("d,mu,sigma", [(200, 0.5, 1.5), (35, 0.5, 1.5), (60, 1.5, 2.0)])
def test_first_passage_has_the_inverse_gaussian_mean_and_variance(d, mu, sigma):
    end = d / mu + 14 * math.sqrt(d * sigma**2 / mu**3)
    steps = 40_000
    dt = end / steps
    mean = second = 0.0
    for i in range(steps):
        t = (i + 0.5) * dt
        survive = 1.0 - cap.fp_cdf(d, mu, sigma, t)
        mean += survive * dt
        second += 2 * t * survive * dt
    assert mean == pytest.approx(d / mu, rel=1e-3)
    assert second - mean**2 == pytest.approx(d * sigma**2 / mu**3, rel=1e-2)


@pytest.mark.parametrize("mu", [-0.2, 0.0])
def test_a_flat_or_shrinking_array_may_never_fill(mu):
    d, sigma = 3.0, 1.5
    assert cap.fp_cdf(d, mu, sigma, 1e9) == pytest.approx(math.exp(2 * mu * d / sigma**2), abs=1e-3)


def test_the_mirrored_term_does_not_overflow():
    # exp(2 mu d / sigma^2) is e^1777 here.
    assert cap.fp_cdf(400, 5.0, 1.5, 80) == pytest.approx(0.5, abs=0.05)
    assert cap.fp_cdf(400, 5.0, 1.5, 10) == pytest.approx(0.0, abs=1e-12)
    assert cap.log_phi(-20.0) == pytest.approx(cap.log_phi(-19.999999), rel=1e-5)


@pytest.mark.parametrize("mu", [-0.2, 0.0, 0.5])
def test_the_formula_matches_a_simulation(mu):
    """Bridge-corrected walk; the script's --montecarlo runs 200,000 paths."""
    ((_, exact, simulated, _),) = [
        row for row in _script().montecarlo(paths=40_000, d=20.0) if row[0] == mu
    ]
    assert exact == pytest.approx(cap.fp_cdf(20.0, mu, cap.SIGMA, 45), abs=1e-12)
    assert simulated == pytest.approx(exact, abs=0.005)


#: headroom, days to full, P(45 d) with mu known, n = 365, 90, 30.
ONE_DAY = [
    (20, 40, 0.6852, 0.6761, 0.6547, 0.6222),
    (35, 70, 0.1384, 0.1522, 0.1865, 0.2444),
    (50, 100, 0.0044, 0.0067, 0.0161, 0.0483),
    (75, 150, 0.0000, 0.0000, 0.0000, 0.0006),
]


@pytest.mark.parametrize("row", ONE_DAY)
def test_the_one_day_table_is_reproduced_by_the_app(row):
    d, *expected = row
    assert [round(v, 4) for v in cap.one_day_row(d, 45)] == expected


def test_the_one_day_table_is_reproduced_by_the_independent_script():
    assert [(int(r[0]), int(r[1])) + tuple(round(v, 4) for v in r[2:]) for r in _script().one_day_table()] == ONE_DAY


def test_quadrature_matches_a_fine_integral_far_from_the_lead_time():
    script = _script()
    for d, t in [(200, 400), (200, 600), (50, 45), (81, 59)]:
        a = cap.predictive_cdf(d, 0.5, 1.5, 90, t)
        b = script.predictive(d, 0.5, 1.5, 1.5 / math.sqrt(90), t)
        assert a == pytest.approx(b, abs=1e-3)


def test_the_predictive_law_becomes_the_known_slope_law_and_is_monotone():
    assert cap.predictive_cdf(35, 0.5, 1.5, 1e12, 45) == pytest.approx(cap.fp_cdf(35, 0.5, 1.5, 45), abs=1e-6)
    by_headroom = [cap.predictive_cdf(d, 0.5, 1.5, 90, 45) for d in range(1, 120, 3)]
    by_lead = [cap.predictive_cdf(35, 0.5, 1.5, 90, t) for t in range(1, 200, 5)]
    assert by_headroom == sorted(by_headroom, reverse=True)
    assert by_lead == sorted(by_lead)


#: (kind, alpha, multiple, window) -> run out, median spare, median order day.
POLICIES = [
    (("predictive", 0.01, 1, 90), (0.005, 62, 285)),
    (("predictive", 0.05, 1, 90), (0.023, 45, 302)),
    (("predictive", 0.10, 1, 90), (0.052, 37, 310)),
    (("predictive", 0.25, 1, 90), (0.157, 22, 324)),
    (("predictive", 0.50, 1, 90), (0.380, 6, 340)),
    (("plain", 0.05, 1, 90), (0.457, 2, 342)),
    (("plain", 0.05, 2, 90), (0.027, 59, 289)),
    (("predictive", 0.05, 1, 30), (0.003, 67, 279)),
    (("plain", 0.05, 1, 30), (0.235, 18, 329)),
]


#: DCI-183's own figures came from a scratch script whose random stream is not
#: known, so they agree only to within the sampling error of 600 paths.
SPEC_RUN_OUT = [0.003, 0.027, 0.052, 0.198, 0.435, 0.482, 0.038, 0.002, 0.213]


def test_the_policy_table_agrees_with_the_spec_within_sampling_error():
    for (_, (ours, _, _)), theirs in zip(POLICIES, SPEC_RUN_OUT):
        se = math.sqrt(max(theirs * (1 - theirs), 0.005) / 600)
        assert abs(ours - theirs) <= 3 * se, (ours, theirs)


@pytest.mark.parametrize("alpha", [0.05, 0.10])
@pytest.mark.parametrize("restart", [False, True])
def test_run_out_stays_under_alpha(alpha, restart):
    """DCI-183 asks for run-out within 0.02 of alpha. It is not: the first day
    the probability crosses alpha is partly chosen by a high slope estimate, so
    fewer arrays run out than alpha. What holds is the safe side."""
    r = cap.simulate_policy(cap.Rule("predictive", alpha, restart_on_alarm=restart))
    assert 0 < r.run_out <= alpha
    if not restart:
        assert r.run_out < alpha - 0.02


STEP = [
    (cap.Rule("plain"), (0.980, 238)),
    (cap.Rule("predictive"), (0.790, 227)),
    (cap.Rule("predictive", restart_on_alarm=True), (0.360, 216)),
]


@pytest.mark.parametrize("rule,expected", STEP)
def test_the_growth_step_table(rule, expected):
    r = cap.simulate_policy(rule, step=True, paths=400)
    assert (round(r.run_out + 1e-9, 3), r.median_order_day) == expected


def test_the_independent_script_walks_to_the_same_orders():
    script = _script()
    assert [round(row[1], 6) for row in script.step_table()] == [
        round(cap.simulate_policy(rule, step=True, paths=400).run_out, 6) for rule, _ in STEP
    ]
    paths = script.make_paths(90, 600, None, script.MU)
    theirs = script.policy_row(paths, 90, "predictive", 0.05)
    ours = cap.simulate_policy(cap.Rule("predictive"))
    assert theirs == (ours.run_out, ours.median_spare_days, ours.median_order_day)


def test_the_detector_finds_a_step_in_about_the_expected_time():
    rng = random.Random(7)
    k, b = cap.CUSUM_K, cap.CUSUM_H + 1.166
    shift = 1.0 / cap.SIGMA
    delays = [
        cap.cusum([rng.gauss(cap.MU_AFTER, cap.SIGMA) for _ in range(400)], cap.MU, cap.SIGMA) + 1
        for _ in range(4000)
    ]
    drift = shift - k
    siegmund = (math.exp(-2 * drift * b) + 2 * drift * b - 1) / (2 * drift**2)
    assert sum(delays) / len(delays) == pytest.approx(siegmund, rel=0.2)
    assert siegmund == pytest.approx(14.1, abs=0.1)
    # DCI-183's 18.5 days is only the leading term, and is more than 20% high.
    assert b / drift == pytest.approx(18.5, abs=0.1)


def test_the_window_restarts_on_an_alarm_and_is_never_shorter_than_15():
    path = cap.example_path(step=True)
    tracker = cap.SlopeTracker(path.increments[: path.history])
    shortest = 90
    for delta in path.increments[path.history :]:
        tracker.advance(delta)
        mu_hat, sigma_hat, n = tracker.estimate()
        shortest = min(shortest, n)
        assert (mu_hat, sigma_hat) == pytest.approx(cap.mean_sd(tracker.inc[-n:]), rel=1e-9)
    assert 15 <= shortest == cap.RESTART_DAYS


def test_most_steady_arrays_see_a_false_alarm():
    share = cap.false_alarm_share()
    assert share == pytest.approx(_script().false_alarm_share())
    assert round(share, 2) == 0.73


def test_the_drawn_seed_is_the_first_that_fits_its_stated_rule():
    def fits(seed):
        for step in (False, True):
            path = cap.make_paths(1, step, seed=seed)[0]
            tracker, first = cap.SlopeTracker(path.increments[: path.history]), None
            for delta in path.increments[path.history : path.history + path.fill_day - 1]:
                tracker.advance(delta)
                first = first or tracker.alarm
            if not step and (first is not None or abs(path.fill_day - 400) > 40):
                return False
            if step and (first is None or first <= cap.STEP_DAY):
                return False
        return True

    assert next(s for s in range(cap.SEED, cap.SEED + 100) if fits(s)) == cap.DISPLAY_SEED


def test_the_drawn_arrays():
    steady = capacity_response("capacity-forecast")
    step = capacity_response("growth-step")
    assert steady.alarm_day is None
    assert cap.STEP_DAY < step.alarm_day <= step.order_day < step.fill_day
    for r in (steady, step):
        by_id = {rule.id: rule for rule in r.rules}
        assert by_id["plain"].run_out > by_id["predictive"].run_out
        assert r.forecast.order_now and r.forecast.p_full_within_lead >= r.alpha
        assert r.forecast.day == r.order_day == by_id["predictive-restart"].order_day
        f = r.forecast
        assert f.days_to_full_p10 < f.days_to_full_median < f.days_to_full_p90
    assert cap.RESTART_DAYS <= step.forecast.window_days < cap.WINDOW
    assert step.forecast.regime_change_day == step.alarm_day


def test_the_alpha_note_does_not_promise_protection_against_a_step():
    step = capacity_response("growth-step")
    assert "no protection" in step.alpha_note
    assert all(rule.run_out > step.alpha for rule in step.rules)
    steady = capacity_response("capacity-forecast")
    assert "less often than alpha" in steady.alpha_note
    assert steady.rules[0].run_out < steady.alpha


def test_the_forecast_on_the_series_is_the_one_on_the_chart():
    r = capacity_response("capacity-forecast")
    day = r.days[r.order_day]
    assert round(r.forecast.days_to_full_median, 1) == day.p50
    assert round(r.capacity_tb - day.used_tb, 1) == r.forecast.headroom_tb


def test_the_routes():
    client = TestClient(app)
    default = client.get("/api/capacity").json()
    assert (default["leadDays"], default["alpha"]) == (45, 0.05)
    assert client.post("/api/capacity/forecast", json={}).json() == default
    longer = client.post("/api/capacity/forecast", json={"leadDays": 90}).json()
    assert longer["orderDay"] < default["orderDay"]
    assert client.get("/api/capacity?series=nope").status_code == 422
    assert client.post("/api/capacity/forecast", json={"alpha": 0.9}).status_code == 422


def test_the_prose_is_leveled_and_says_what_is_illustrative():
    r = capacity_response("capacity-forecast")
    for field in ("intro", "alpha_note", "cusum_note", "honesty"):
        texts = {getattr(leveled(r, level), field) for level in (1, 3, 5)}
        assert len(texts) == 3, field
    assert "illustrative" in r.honesty and "not a description" in r.honesty
    assert leveled(r, 3) == r
