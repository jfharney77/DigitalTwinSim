"""DCI-225: seats per link, over the trace's own rates."""

from __future__ import annotations

import random

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import seats
from app.engine import simulate
from app.main import app

client = TestClient(app)
MIX = seats.seat_mix()

TABLE = {
    500: (7, 12, 10, 9, 18),
    1000: (15, 27, 24, 22, 36),
    10000: (150, 333, 323, 315, 367),
}


def test_pure():
    assert_engine_is_pure(seats)


def test_the_rates_are_the_engines():
    by_phase = {s.phase: s.pixels_down_mbps for s in simulate()}
    body = client.get("/api/seats").json()
    assert {r["phase"]: r["rateMbps"] for r in body["mix"]} == {p: by_phase[p] for p in seats.SHARES}
    assert sum(r["sharePercent"] for r in body["mix"]) == 100


def test_mean_and_spread():
    assert seats.mean_rate(MIX) == pytest.approx(24.5)
    assert seats.rate_sd(MIX) == pytest.approx(19.31, abs=0.005)
    assert max(r for r, _ in MIX) == 60


def test_the_table():
    body = client.get("/api/seats").json()
    for link in body["links"]:
        cells = [c["seats"] for c in body["choices"] if c["linkMbps"] == link["linkMbps"]]
        assert (link["peakSized"], *cells, link["averageSized"]) == TABLE[link["linkMbps"]]


def test_each_count_is_the_last_one_inside_its_risk():
    cap = seats.usable_mbps(1000)
    for eps in seats.RISKS:
        n = seats.seats(cap, eps)
        assert seats.overflow(n, cap) <= eps < seats.overflow(n + 1, cap)
    assert seats.overflow(seats.usable_mbps(1000) // 60, cap) == 0


def test_average_sizing_runs_short_often():
    for link in client.get("/api/seats").json()["links"]:
        assert link["averageSizedOverflow"] > 0.4


def test_sharing_improves_as_the_link_grows():
    """The claim in the table: 2.2 times the peak count at 10 GbE, 1.6 at 1 GbE."""
    small = TABLE[1000][2] / TABLE[1000][0]
    large = TABLE[10000][2] / TABLE[10000][0]
    assert small == pytest.approx(1.6, abs=0.05)
    assert large == pytest.approx(2.2, abs=0.05)


def test_monte_carlo_agrees_within_its_99_percent_interval():
    rng = random.Random(225)
    rates, weights = zip(*MIX)
    cap, n, trials = seats.usable_mbps(1000), 27, 60_000
    exact = seats.overflow(n, cap)
    hits = sum(sum(rng.choices(rates, weights, k=n)) > cap for _ in range(trials))
    half = 2.576 * (exact * (1 - exact) / trials) ** 0.5
    assert abs(hits / trials - exact) <= half


def test_a_named_link_and_risk():
    chosen = client.get("/api/seats?cap=1000&eps=0.001").json()["chosen"]
    assert chosen["seats"] == 24
    assert sum(chosen["histogram"]) == pytest.approx(1, abs=1e-4)
    assert client.get("/api/seats").json()["chosen"] is None
    assert client.get("/api/seats?cap=0").status_code == 422


def test_the_uplink_is_never_the_limit():
    for c in client.get("/api/seats").json()["choices"]:
        assert c["uplinkMbps"] < 0.01 * c["usableMbps"] * 1.0 + 1
    assert 1000 * max(s.input_up_kbps for s in simulate()) / 1000 == 40
