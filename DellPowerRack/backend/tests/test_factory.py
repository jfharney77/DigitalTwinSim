"""DCI-215: the factory test bay queue."""

from __future__ import annotations

import heapq
import math
import random

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import factory as fx
from app.main import app


def test_module_is_pure():
    assert_engine_is_pure(fx)


def test_stage_times_come_from_the_trace():
    t = fx.stage_times()
    assert t == {"integration": 40, "test": 72, "transit": 168, "site": 6.5}
    assert sum(t.values()) == 286.5


def test_bays_needed():
    assert (fx.bays_needed(2, 40), fx.bays_needed(2, 72)) == (1, 1)
    assert (fx.bays_needed(4, 40), fx.bays_needed(4, 72)) == (1, 2)
    assert round(fx.utilisation(2, 40), 2) == 0.48 and round(fx.utilisation(2, 72), 2) == 0.86
    assert round(fx.utilisation(4, 40), 2) == 0.95 and round(fx.utilisation(4, 72), 2) == 1.71
    assert 72 / 40 == 1.8 and round(168 / 72, 2) == 2.33


def test_the_md1_table():
    assert [round(fx.wait_md1(r, 72), 1) for r in (1, 1.5, 2, 2.2)] == [27.0, 64.8, 216.0, 594.0]
    assert [round(286.5 + fx.wait_md1(r, 72), 1) for r in (1, 1.5, 2, 2.2)] == [
        313.5, 351.3, 502.5, 880.5]
    assert fx.wait_md1(2.4, 72) is None


def test_retests():
    mean, var = fx.retest_service(72, 0.10)
    assert mean == pytest.approx(75.2)
    ten = fx.wait_mg1(2, mean, var)
    assert ten == pytest.approx(327, rel=0.02)
    assert fx.wait_mg1(2, *fx.retest_service(72, 0.20)) == pytest.approx(563, rel=0.02)
    # Nearly all of the rise is the extra load, not the extra variability.
    load_only = fx.wait_md1(2, mean)
    assert (load_only - 216) / (ten - 216) > 0.9


def test_two_bays_on_their_own():
    assert fx.wait_mdc(2, 72, 2, corrected=False) == pytest.approx(8.1, rel=0.02)
    assert fx.wait_mdc(4, 72, 2, corrected=False) == pytest.approx(100, rel=0.02)
    assert fx.wait_mdc(2, 72, 1) == pytest.approx(216)


def _des(rate, bays, p=0.0, tandem=False, racks=200_000, seed=215):
    """A discrete-event line, independent of the formulas."""
    rng = random.Random(seed)
    order = free_in = waited_in = waited = 0.0
    free = [0.0] * bays
    for _ in range(racks):
        order += rng.expovariate(rate / 168)
        at = order
        if tandem:
            start = max(order, free_in)
            waited_in += start - order
            free_in = at = start + 40
        first = heapq.heappop(free)
        start = max(at, first)
        waited += start - at
        heapq.heappush(free, start + 72 + (32 if rng.random() < p else 0))
    return waited_in / racks, waited / racks


@pytest.mark.parametrize("rate,bays", [(1, 1), (1.5, 1), (2, 1), (2, 2), (4, 2)])
def test_station_formulas_within_5_percent_of_simulation(rate, bays):
    assert fx.utilisation(rate, 72, bays) <= 0.9
    want = _des(rate, bays)[1]
    got = fx.wait_md1(rate, 72) if bays == 1 else fx.wait_mdc(rate, 72, bays)
    assert got == pytest.approx(want, rel=0.05)


def test_pk_within_5_percent_of_simulation():
    assert fx.station_wait(2, 1, 0.10) == pytest.approx(_des(2, 1, 0.10)[1], rel=0.05)


def test_one_bay_each_the_two_waits_add_to_the_slower_station_alone():
    for rate in (1, 2):
        integration, test, method = fx.line_waits(rate, 1, 0, False)
        assert method == "exact"
        assert integration + test == pytest.approx(fx.wait_md1(rate, 72))
        sim_in, sim_test = _des(rate, 1, tandem=True)
        assert integration == pytest.approx(sim_in, rel=0.05)
        assert test == pytest.approx(sim_test, rel=0.05)


@pytest.mark.parametrize("rate", [2, 4])
def test_with_two_test_bays_all_the_waiting_is_for_integration(rate):
    integration, test, _ = fx.line_waits(rate, 2, 0, False)
    sim_in, sim_test = _des(rate, 2, tandem=True)
    assert test == 0 and sim_test == 0
    assert integration == pytest.approx(sim_in, rel=0.05)
    assert integration == pytest.approx({2: 18.2, 4: 400}[rate], rel=0.01)


@pytest.mark.parametrize("p", [0.1, 0.2])
def test_retests_on_one_bay_the_line_total_is_about_the_station_wait(p):
    integration, test, method = fx.line_waits(2, 1, p, False)
    assert method == "approximate"
    sim_in, sim_test = _des(2, 1, p, tandem=True)
    assert integration + test == pytest.approx(sim_in + sim_test, rel=0.05)


def test_retests_on_two_bays_leave_a_small_test_wait():
    integration, test, method = fx.line_waits(3, 2, 0.2, False)
    assert method == "simulated"
    assert test == pytest.approx(_des(3, 2, 0.2, tandem=True)[1], rel=0.08)
    assert test < integration / 5


def test_scheduled_arrivals_do_not_wait_without_retests():
    assert fx.line_waits(2.3, 1, 0, True) == (0.0, 0.0, "exact")
    assert fx.line_waits(2.4, 1, 0, True) == (None, None, "unstable")
    assert fx.line_waits(2, 1, 0.1, True)[1] > 0


def test_endpoints():
    client = TestClient(app)
    got = client.get("/api/factory?ratePerWeek=2&testBays=1&retestPct=10").json()
    assert got == client.get("/api/factory").json() == client.post("/api/factory", json={}).json()
    assert got["selected"]["stationWaitHours"] == pytest.approx(327, rel=0.02)
    none = client.get("/api/factory?ratePerWeek=2&retestPct=0").json()["selected"]
    assert none["leadTimeHours"] == pytest.approx(502.5)
    assert client.get("/api/factory?ratePerWeek=4").json()["selected"]["leadTimeHours"] is None
    assert client.get("/api/factory?testBays=0").status_code == 422
    assert client.get("/api/factory?level=1").json()["lineNote"] != got["lineNote"]
    assert math.isfinite(got["selected"]["leadTimeHours"])
