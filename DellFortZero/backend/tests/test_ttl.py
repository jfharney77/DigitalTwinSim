"""The grant-lifetime planner (DCI-175)."""

from __future__ import annotations

import ast
import math
import random
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.engine import simulate
from app.main import app
from app.ttl import (
    TtlInputs,
    decision_rate,
    exposure_s,
    mean_decision_s,
    plan,
    storm_renewals,
    storm_renewals_redrawn,
    table,
    ttl_floor,
)

# T, decisions/s, load %, mean ms, exposure no push, exposure push D = 20
TABLE = [
    (300, 6.7, 13, 23, 150, 19.3),
    (120, 16.7, 33, 30, 60, 18.3),
    (60, 33.3, 67, 60, 30, 16.7),
    (45, 44.4, 89, 180, 22.5, 15.6),
    (40, 50.0, 100, None, 20, 15.0),
]


def test_the_five_row_table_reproduces():
    for r, want in zip(table(TtlInputs()), TABLE):
        got = (
            r.ttl_s,
            round(r.decisions_per_s, 1),
            round(r.load * 100),
            None if r.mean_decision_s is None else round(r.mean_decision_s * 1000),
            round(r.exposure_no_push_s, 1),
            round(r.exposure_push_s, 1),
        )
        assert got == want


def test_exposure_has_its_two_forms_and_never_falls_as_the_ttl_grows():
    assert exposure_s(300, None) == 150
    assert exposure_s(300, 20) == pytest.approx(20 - 400 / 600)
    assert exposure_s(10, 20) == 5  # shorter than the delay: expiry wins
    for d in (None, 0, 5, 20, 90):
        values = [exposure_s(t, d) for t in range(1, 601)]
        assert all(b >= a - 1e-12 for a, b in zip(values, values[1:])), d


def test_decision_time_never_rises_with_the_ttl_and_is_infinite_at_the_floor():
    assert ttl_floor(2000, 50) == 40
    assert ttl_floor(2000, 50, 0.5) == 80
    for t in (1, 20, 40):
        assert math.isinf(mean_decision_s(t, 2000, 50))
    values = [mean_decision_s(t, 2000, 50) for t in range(41, 601)]
    assert all(b <= a for a, b in zip(values, values[1:]))
    assert decision_rate(300, 2000) == pytest.approx(20 / 3)


def test_the_storm_rule():
    assert storm_renewals(2000, 50, 0.5, 0.1, 120) == 7
    assert storm_renewals(2000, 50, 0.5, 0.0, 120) is None
    assert storm_renewals(2000, 50, 0.5, 0.1, 60) is None  # settled rate over target
    assert storm_renewals_redrawn(2000, 50, 0.5, 0.1, 120) == 85


def _peak_rate(times: list[float], window: float) -> float:
    """Arrivals per second in the busiest of the fixed bins of ``window``."""
    low, counts = min(times), {}
    for t in times:
        counts[int((t - low) / window)] = counts.get(int((t - low) / window), 0) + 1
    return max(counts.values()) / window


def test_the_storm_rules_match_a_simulated_morning():
    """S sessions start together. Drawn once, the k-th renewals are spread
    evenly over k*j*T; redrawn each time they pile up in the middle, and after
    the same seven renewals the peak is still far over the target."""
    rng = random.Random(175)
    s, mu, rho, j, ttl = 200_000, 5_000, 0.5, 0.1, 120.0
    k = storm_renewals(s, mu, rho, j, ttl)
    assert k == 7
    once = [k * rng.uniform(ttl * (1 - j), ttl) for _ in range(s)]
    assert _peak_rate(once, k * j * ttl / 20) == pytest.approx(rho * mu, rel=0.15)
    redrawn = [sum(rng.uniform(ttl * (1 - j), ttl) for _ in range(k)) for _ in range(s)]
    assert _peak_rate(redrawn, 4.0) > 2.5 * rho * mu


def test_the_default_lifetime_is_the_traces_and_the_trace_is_untouched():
    assert TtlInputs().ttl_s == 300
    assert all(s.implicit_trust_grants == 0 for s in simulate())


def test_the_routes():
    client = TestClient(app)
    body = client.get("/api/ttl").json()
    assert [r["ttlS"] for r in body["rows"]] == [300, 120, 60, 45, 40]
    assert body["rows"][-1]["meanDecisionS"] is None
    off = client.post("/api/ttl", json={"detectDelayS": None, "ttlS": 60}).json()
    assert off["chosen"]["exposurePushS"] is None
    assert off["chosen"]["exposureNoPushS"] == 30
    assert client.post("/api/ttl", json={"jitter": 1}).status_code == 422
    assert plan(TtlInputs()).burst_drain_s == 40


def test_the_planner_is_pure():
    tree = ast.parse((Path(__file__).parents[1] / "app" / "ttl.py").read_text())
    names = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    names |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert names <= {"__future__", "math", "pydantic", "twinkit.models", "engine"}
