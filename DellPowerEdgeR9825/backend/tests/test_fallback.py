"""DCI-195: the closed-form hold, checked against a numerical minimum."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import OLD_IDLE_W, OLD_SERVERS, simulate
from app.fallback import (
    HoldInputs,
    best_hold,
    cold_cost,
    cold_hold,
    cost,
    hourly_cost,
    report,
    tail_best_hold,
    tail_cost,
    trace_hold_h,
)
from app.main import app as api
from twinkit.testing import assert_engine_is_pure

#: theta, T*, J(T*), J(168), J(0): the spec's worked table.
TABLE = [
    (24, 119.0, 83.7, 100.1, 2000.0),
    (72, 277.9, 204.7, 292.2, 2000.0),
    (168, 506.2, 394.4, 834.0, 2000.0),
]


def test_the_module_is_pure():
    import app.fallback

    assert_engine_is_pure(app.fallback)


def test_the_defaults_come_from_the_twin():
    inputs = HoldInputs()
    assert inputs.idle_kw == OLD_IDLE_W * OLD_SERVERS / 1000 == 3.25
    assert hourly_cost(inputs) == pytest.approx(0.585)
    assert trace_hold_h() == 168


@pytest.mark.parametrize("theta,t_star,j_star,j_trace,j_now", TABLE)
def test_the_worked_table(theta, t_star, j_star, j_trace, j_now):
    inputs = HoldInputs(theta_h=theta)
    t, j = best_hold(inputs)
    assert round(t, 1) == t_star
    assert round(j, 1) == j_star
    assert round(cost(168, inputs), 1) == j_trace
    assert cost(0, inputs) == pytest.approx(j_now)
    assert j == pytest.approx(hourly_cost(inputs) * (t + theta))


def _grid_minimum(f, upto: float = 1500.0) -> float:
    return min((i / 10 for i in range(int(upto * 10) + 1)), key=f)


@pytest.mark.parametrize("theta", [24, 72, 168])
def test_closed_forms_match_a_tenth_of_an_hour_grid(theta):
    inputs = HoldInputs(theta_h=theta)
    assert best_hold(inputs)[0] == pytest.approx(
        _grid_minimum(lambda h: cost(h, inputs)), abs=0.1)
    assert tail_best_hold(inputs)[0] == pytest.approx(
        _grid_minimum(lambda h: tail_cost(h, inputs)), abs=0.1)


def test_no_hold_when_the_risk_is_smaller_than_the_running_cost():
    inputs = HoldInputs(rollback_cost=500, p_need=0.05)  # L p = 25 <= theta c_h = 42
    assert best_hold(inputs) == (0.0, pytest.approx(25.0))
    assert tail_best_hold(HoldInputs(p_need=0))[0] == 0.0
    assert cold_hold(HoldInputs(p_need=0)) == (0.0, 0.0, 0.0)


def test_the_marker_moves_with_theta_and_price():
    holds = [best_hold(HoldInputs(theta_h=h))[0] for h in (24, 72, 168)]
    assert holds == sorted(holds)
    dear = best_hold(HoldInputs(price_per_kwh=0.24))[0]
    assert best_hold(HoldInputs())[0] - dear == pytest.approx(72 * 0.6931, abs=0.1)


@pytest.mark.parametrize("theta", [24, 72, 168])
def test_the_heavy_tail_asks_for_longer_at_the_default_figures(theta):
    """The claim ``TAIL_NOTE`` makes."""
    inputs = HoldInputs(theta_h=theta)
    assert tail_best_hold(inputs)[0] > best_hold(inputs)[0]


def test_the_cold_hold_is_a_minimum_and_never_pulls_before_switching_off():
    for inputs in (HoldInputs(), HoldInputs(cold_rollback_cost=39_000)):
        hot, racked, j = cold_hold(inputs)
        assert 0 <= hot <= racked
        assert j == pytest.approx(cold_cost(hot, racked, inputs))
        for dh, dr in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1)):
            h, r = hot + dh, racked + dr
            if 0 <= h <= r:
                assert cold_cost(h, r, inputs) >= j - 1e-9
    hot, racked, _ = cold_hold(HoldInputs())
    assert (round(hot, 1), round(racked, 1)) == (178.1, 268.5)
    one = cold_hold(HoldInputs(cold_rollback_cost=39_000))
    assert one[0] == one[1]


def test_the_endpoints_answer_and_leave_the_trace_alone():
    client = TestClient(api)
    before = [s.model_dump() for s in simulate()]
    got = client.get("/api/fallback").json()
    assert got["bestHoldH"] == 277.9 and got["traceHoldH"] == 168
    assert got == report(HoldInputs()).model_dump(by_alias=True)
    mine = client.post("/api/fallback", json={"thetaH": 24}).json()
    assert mine["bestHoldH"] == 119.0
    assert client.post("/api/fallback", json={"pNeed": 2}).status_code == 422
    assert before == [s.model_dump() for s in simulate()]


def test_the_copy_is_levelled():
    client = TestClient(api)
    intros = [client.get(f"/api/fallback?level={n}").json()["intro"] for n in (1, 3, 5)]
    assert len(set(intros)) == 3 and len(intros[0]) > len(intros[2])
