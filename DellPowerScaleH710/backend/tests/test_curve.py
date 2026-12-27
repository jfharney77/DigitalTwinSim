"""The read curves behind the policy's thresholds (DCI-235)."""

import math

import pytest
from fastapi.testclient import TestClient

from app import curve as C
from app.engine import COLD_DAYS, YOUNG_DAYS, target_pool
from app.main import app
from twinkit.testing import assert_engine_is_pure

EXP, TAIL = C.fit("exponential"), C.fit("longtail")
client = TestClient(app)


def test_module_is_pure():
    assert_engine_is_pure(C)


def test_both_fits_pass_through_the_traces_first_two_figures():
    assert C.FIT_POINTS == ((0, 400), (30, 12))
    for c in (EXP, TAIL):
        for day, reads in C.FIT_POINTS:
            assert c.rate(day) == pytest.approx(reads, rel=1e-12)
    assert EXP.scale == pytest.approx(8.56, abs=0.005)
    assert TAIL.scale == pytest.approx(0.928, abs=0.0005)


@pytest.mark.parametrize("truth,fit", [(EXP, C.fit_exponential), (TAIL, C.fit_hyperbolic)])
def test_a_fit_through_many_points_recovers_its_curve(truth, fit):
    got = fit([(d, truth.rate(d)) for d in (0, 3, 10, 30, 60)])
    assert (got.r0, got.scale) == pytest.approx((truth.r0, truth.scale))


@pytest.mark.parametrize("fit", [C.fit_exponential, C.fit_hyperbolic])
def test_a_rising_or_single_point_fit_is_refused(fit):
    for points in ([(0, 1), (10, 5)], [(5, 3)]):
        with pytest.raises(ValueError):
            fit(points)


@pytest.mark.parametrize("c", [EXP, TAIL])
def test_the_integral_matches_a_numeric_sum(c):
    n, a, b = 20000, 5, 300
    h = (b - a) / n
    numeric = sum(c.rate(a + (i + 0.5) * h) for i in range(n)) * h
    assert C.reads_between(c, a, b) == pytest.approx(numeric, rel=1e-5)
    assert C.reads_between(c, b, a) == 0


def test_the_day_30_move_costs_thirteen_times_more_on_the_long_tail():
    e = C.extra_wait_hours(EXP, 30, "flash", "h710")
    t = C.extra_wait_hours(TAIL, 30, "flash", "h710")
    assert e == pytest.approx(3.17, abs=0.01)
    assert t == pytest.approx(40.9, abs=0.05)
    assert 12.5 < t / e < 13.5
    assert C.extra_wait_hours(TAIL, 30, "flash", "a310") == pytest.approx(71.5, abs=0.05)


def test_cold_days_to_the_day():
    assert int(C.cold_day(EXP, 1)) == 51
    assert int(C.cold_day(EXP, 1 / 30)) == 80
    assert C.cold_day(EXP, 1000) == 0
    for c in (EXP, TAIL):
        assert c.rate(C.cold_day(c, 0.5)) == pytest.approx(0.5)


def test_neither_curve_predicts_the_traces_quiet_stretch():
    assert C.LAST_READ_DAY == 34
    assert C.p_no_read(TAIL, 34, 180) < 1e-50
    assert C.p_no_read(EXP, 34, 180) < 1e-20


def test_the_long_tail_never_costs_less_from_day_30():
    for young in range(30, 366, 5):
        assert C.extra_wait_hours(TAIL, young, "flash", "h710") >= C.extra_wait_hours(
            EXP, young, "flash", "h710")
        for cold in (30, 90, 180, 365):
            e, t = C.policy_bet(young, cold).curves
            assert t.wait_hours >= e.wait_hours


def test_the_archive_rule_fires_on_one_curve_only():
    for cold in (90, 180):
        day = C.archive_day(EXP, 30, cold)
        assert C.p_no_read(EXP, day - cold, cold) == pytest.approx(0.5)
        assert C.archive_day(TAIL, 30, cold) is None
    assert round(C.archive_day(EXP, 30, 180)) == 253
    assert round(C.archive_day(EXP, 30, 90)) == 163


def test_the_policy_itself_is_untouched():
    b = C.policy_bet()
    assert (b.young_days, b.cold_days) == (YOUNG_DAYS, COLD_DAYS) == (30, 180)
    assert target_pool(31, 0) == "h710" and target_pool(215, 181) == "a310"


def test_endpoint():
    both = client.get("/api/policy").json()
    assert [c["kind"] for c in both["curves"]] == ["exponential", "longtail"]
    one = client.get("/api/policy?curve=longtail&young=45&cold=90").json()
    assert [c["kind"] for c in one["curves"]] == ["longtail"]
    assert (one["youngDays"], one["coldDays"]) == (45, 90)
    for bad in ("curve=linear", "young=0", "cold=0", "cold=9999"):
        assert client.get(f"/api/policy?{bad}").status_code == 422
    assert all(math.isfinite(p["readsPerDay"]) for c in both["curves"] for p in c["points"])
