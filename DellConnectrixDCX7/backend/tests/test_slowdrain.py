"""Slow drain from credits (DCI-148): app/slowdrain.py, app/credits_trace.py
and GET /api/slowdrain. The constant model stays the default and is pinned
by the golden digests and test_engine.py; these tests pin the credit model."""

from __future__ import annotations

import importlib.util
import itertools
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.credits_trace as credits_module
import app.slowdrain as slowdrain_module
from app.engine import BASE_GBPS, SLOW_DEVICE, simulate
from app.main import app
from app.slowdrain import (
    F_PORT_CREDITS,
    HOLD_TIME_MS,
    REMEDIES,
    coupled_rates,
    engine_case,
    fill_time_us,
    full_queue_wait_us,
    hold_time_discards,
    isl_victim_case,
    queue_scales,
    zero_credit_fraction,
    zero_credit_ticks_per_s,
)
from twinkit.testing import assert_engine_is_pure

V, S, D = "host-h2>stor-s2", "host-h3>stor-s2", "host-h1>stor-s1"


def test_modules_are_pure():
    assert_engine_is_pure(slowdrain_module)
    assert_engine_is_pure(credits_module)


@pytest.mark.parametrize("r,victim,stall", [
    (0.5, 1.5, 950_000), (1.0, 3.0, 900_000), (2.0, 6.0, 800_000),
    (3.0, 9.0, 700_000), (5.0, 15.0, 500_000), (10.0, 30.0, 0),
])
def test_coupling_table(r, victim, stall):
    rates = coupled_rates(engine_case(BASE_GBPS, SLOW_DEVICE, r))
    assert rates[V] == victim
    assert rates[S] == min(r, 10.0)
    assert rates[D] == 40.0  # the other array port is not touched
    assert slowdrain_module.stall_micros(30.0, rates[V]) == stall


def test_engine_constant_matches_a_drain_of_three_not_one():
    """The engine's 700,000 µs/s is what a 3 Gb/s drain gives."""
    assert coupled_rates(engine_case(BASE_GBPS, SLOW_DEVICE, 3.0))[V] == 9.0


def test_remedy_table():
    for remedy, shared, isl in (("none", 3.0, 3.0), ("quarantine", 3.0, 30.0), ("throttle", 30.0, 30.0)):
        assert coupled_rates(engine_case(BASE_GBPS, SLOW_DEVICE, 1.0, remedy))[V] == shared
        assert coupled_rates(isl_victim_case(1.0, remedy))["host-h2>stor-s1"] == isl
        # the slow host keeps its drain under every remedy
        assert coupled_rates(engine_case(BASE_GBPS, SLOW_DEVICE, 1.0, remedy))[S] == 1.0


def test_scales_in_unit_interval_and_monotone_in_drain():
    drains = [x / 4 for x in range(0, 61)]
    for remedy in REMEDIES:
        last = -1.0
        for r in drains:
            case = engine_case(BASE_GBPS, SLOW_DEVICE, r, remedy)
            assert all(0.0 <= s <= 1.0 for s in queue_scales(case).values())
            v = coupled_rates(case)[V]
            assert 0.0 <= v <= 30.0 and v >= last - 1e-12
            last = v


def test_fixed_point_on_random_demands():
    """Victim never above demand, the slow flow never above its drain, and a
    larger drain never hurts anyone."""
    for d_v, d_s, r in itertools.product((5, 20, 30, 50), (2, 10, 25), (0.0, 0.5, 1, 4, 30)):
        base = {("host-h1", "stor-s1"): 40.0, ("host-h2", "stor-s2"): float(d_v), ("host-h3", "stor-s2"): float(d_s)}
        lo = coupled_rates(engine_case(base, SLOW_DEVICE, r))
        hi = coupled_rates(engine_case(base, SLOW_DEVICE, r + 1))
        assert lo[V] <= d_v and lo[S] <= min(r, d_s) + 1e-9
        assert all(hi[k] >= lo[k] - 1e-9 for k in lo)


def test_regimes():
    assert fill_time_us(8, 0.25, 1.0) == pytest.approx(10.2, abs=0.05)
    assert fill_time_us(32, 0.25, 1.0) == pytest.approx(40.9, abs=0.05)
    assert full_queue_wait_us(8, 4.0) == pytest.approx(34.4, abs=0.05)
    assert full_queue_wait_us(32, 4.0) == pytest.approx(137.5, abs=0.05)
    assert full_queue_wait_us(8, 4.0) < HOLD_TIME_MS * 1000  # slow drain never discards
    assert zero_credit_fraction(1.0) == pytest.approx(0.983, abs=0.001)
    assert zero_credit_ticks_per_s(zero_credit_fraction(1.0)) == pytest.approx(393_000, rel=0.001)
    stuck = hold_time_discards(engine_case(BASE_GBPS, SLOW_DEVICE, 0.0))
    assert stuck["discardsPerSecond"] == F_PORT_CREDITS / (HOLD_TIME_MS / 1000)


def _phase(trace, phase):
    (s,) = [s for s in trace if s.phase == phase]
    return s


def test_credit_trace_slowdrain_step():
    trace = simulate(slowdrain_model="credits")
    s = _phase(trace, "slowdrain")
    assert s.flow_gbps[V] == 3.0 and s.victim_stall_micros_per_sec == 900_000
    assert s.tx_credit_zero_pct["host-h3"] > 95 and s.tx_credit_zero_pct["host-h2"] < 1
    assert s.frames_discarded_hold_time == 0
    q = _phase(trace, "quarantine")
    assert q.flow_gbps[V] == 3.0 and "first hop" in q.remedy


def test_credit_trace_keeps_everything_before_slowdrain():
    constant = simulate()
    credits = simulate(slowdrain_model="credits")
    assert len(constant) == len(credits)
    base_fields = set(type(constant[0]).model_fields)
    for a, b in zip(constant, credits):
        if a.phase in ("slowdrain", "quarantine", "steady"):
            continue
        assert a.model_dump() == b.model_dump(include=base_fields)
    for b in credits:
        assert b.frames_sent_without_credit == 0
        assert b.frames_outside_zone == 0


def test_stuck_discards_only_after_the_hold_time():
    trace = simulate(slowdrain_model="credits", scenario="stuck")
    hold_s = HOLD_TIME_MS / 1000
    previous = None
    start = None
    for s in trace:
        assert s.frames_sent_without_credit == 0
        if s.phase == "slowdrain":
            start = previous.elapsed_seconds
        if start is not None:
            span = s.elapsed_seconds - start
            assert s.frames_discarded_hold_time == int(max(0.0, span - hold_s) * F_PORT_CREDITS / hold_s)
            assert s.flow_gbps[S] == 0.0 and s.flow_gbps[V] < 0.01
            assert s.tx_credit_zero_pct["host-h3"] == 100.0
        else:
            assert s.frames_discarded_hold_time == 0
        previous = s
    assert start is not None


def test_endpoint():
    client = TestClient(app)
    r = client.get("/api/slowdrain")
    assert r.status_code == 200
    body = r.json()
    assert body["model"]["model"] == "credits"
    assert body["trace"][9]["flowGbps"][V] == 3.0
    assert client.get("/api/slowdrain", params={"scenario": "stuck"}).status_code == 200
    assert client.get("/api/slowdrain", params={"scenario": "nope"}).status_code == 422
    # the constant model is still what /api/fabric serves
    assert client.get("/api/fabric").json()["trace"][9]["flowGbps"][V] == 9.0


def _tables():
    path = Path(__file__).resolve().parents[2] / "scripts" / "slowdrain_tables.py"
    spec = importlib.util.spec_from_file_location("slowdrain_tables", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_simulator_agrees_with_the_closed_forms():
    """A short run of the frame-level check (the script runs 50 ms per row)."""
    rows = _tables().check(ms=20.0)
    bad = [r for r in rows if not r[3]]
    assert not bad, bad
    assert len(rows) >= 20
