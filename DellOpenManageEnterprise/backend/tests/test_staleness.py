"""DCI-214: how stale the compliance view is between inventories."""

from __future__ import annotations

import math
import random

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import staleness as st
from app.main import app

LAM = 1 / 2160  # one change per server per 90 days


def test_module_is_pure():
    assert_engine_is_pure(st)


def test_the_table():
    rows = st.staleness_table(500, LAM)
    assert [round(r.misreported, 2) for r in rows] == [0.69, 2.77, 8.24, 18.95, 74.8]
    assert [r.mean_hours_to_see for r in rows] == [3, 12, 36, 84, 360]


def test_fully_right_depends_on_the_schedule():
    """The spec's 50.0 % and 6.3 % are e^(-n f): inventories spread out."""
    six, day = st.staleness_table(500, LAM, (6, 24))
    assert round(math.exp(-six.misreported), 3) == 0.500
    assert round(math.exp(-day.misreported), 3) == 0.063
    assert six.right_spread == pytest.approx(math.exp(-six.misreported), abs=0.002)
    assert day.right_spread == pytest.approx(math.exp(-day.misreported), abs=0.002)
    assert round(six.right_together, 3) == 0.540
    assert round(day.right_together, 3) == 0.179


def test_six_servers_are_too_few_to_show_it():
    day, week = st.staleness_table(6, LAM, (24, 168))
    assert round(day.misreported, 2) == 0.03
    assert round(week.misreported, 2) == 0.23


def test_square_root_rule():
    c = 4 / 60
    assert [round(st.best_interval(c, w, LAM)) for w in (0.01, 0.05, 0.2)] == [170, 76, 38]
    assert st.best_interval(c, 0.05, 4 * LAM) == pytest.approx(
        st.best_interval(c, 0.05, LAM) / 2
    )
    assert st.best_interval(c, 0.05, 2 * LAM) == pytest.approx(
        st.best_interval(c, 0.05, LAM) / math.sqrt(2)
    )


@pytest.mark.parametrize("hours", [24, 168])
def test_monte_carlo_agrees_within_5_percent(hours):
    """500 servers inventoried together, seed 214. One simulated year gives
    about 2,000 changes, enough for the server-hours; the share of time the
    whole view is right has one sample an interval, so it runs ten years."""
    rng = random.Random(214)
    n, years = 500, 10 if hours == 24 else 1
    runs = years * 8760 // hours
    wrong_hours = 0.0
    first = [hours] * runs  # per interval, when the first server changes
    for _ in range(n):
        t = rng.expovariate(LAM)
        seen_until = -1
        while t < runs * hours:
            k = int(t // hours)
            if k != seen_until:  # the first change since the last inventory
                wrong_hours += hours - (t - k * hours)
                first[k] = min(first[k], t - k * hours)
                seen_until = k
            t += rng.expovariate(LAM)
    row = st.fleet_view(n, LAM, hours)
    total = runs * hours
    assert wrong_hours == pytest.approx(row.misreported * total, rel=0.05)
    if hours == 24:
        assert sum(first) / total == pytest.approx(row.right_together, rel=0.05)


def test_monte_carlo_spread_inventories():
    """Phases spread over the day: servers are independent."""
    rng = random.Random(214)
    n, hours = 500, 6
    row = st.fleet_view(n, LAM, hours)
    trials, right = 20_000, 0
    for _ in range(trials):
        right += all(
            rng.random() > 1 - math.exp(-LAM * hours * ((i + rng.random()) / n))
            for i in range(n)
        )
    assert right / trials == pytest.approx(row.right_spread, rel=0.05)


def test_endpoints():
    client = TestClient(app)
    got = client.get("/api/staleness").json()
    assert round(got["selected"]["misreported"], 2) == 2.77
    assert round(got["bestHours"]) == 76
    assert client.post("/api/staleness", json={}).json() == got
    spec = client.get("/api/staleness?n=500&daysBetweenChanges=90&c=4&w=0.05").json()
    assert spec == got
    assert client.get("/api/staleness?daysBetweenChanges=0").status_code == 422
    assert client.get("/api/staleness?level=1").json()["scheduleNote"] != got["scheduleNote"]
