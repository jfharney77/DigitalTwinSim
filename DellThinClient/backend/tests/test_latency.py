"""How far the desktop can be (DCI-289): the split of the trace's 28 ms, the
reach table, and the spec's own table beside the corrected one."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from twinkit.testing import assert_engine_is_pure

from app import latency as M
from app.engine import simulate
from app.latency_panel import LATENCY, WORKED_DISTANCE_KM
from app.leveling import LEVELS
from app.main import app as api

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "latency.json"

# budget ms, fps, jitter ms -> reach km. Half a frame is 500/fps ms exactly.
REAL = [
    (28, 60, 0, 511.1),
    (50, 60, 5, 1644.4),
    (100, 60, 5, 4977.8),
    (50, 30, 5, 1088.9),
    (100, 30, 5, 4422.2),
]

# The spec's table, which rounds the frame wait to 8 ms (and 16 ms at 30 fps).
SPEC = [
    (28, 8.0, 0, 530),
    (50, 8.0, 5, 1670),
    (100, 8.0, 5, 5000),
    (50, 16.0, 5, 1130),
    (100, 16.0, 5, 4470),
]


@pytest.mark.parametrize("budget,fps,jitter,km", REAL)
def test_the_reach_table(budget, fps, jitter, km):
    assert M.reach_km(budget, M.fixed_ms(fps=fps), jitter) == pytest.approx(km, abs=0.05)


@pytest.mark.parametrize("budget,wait,jitter,km", SPEC)
def test_the_spec_table_is_this_arithmetic_with_the_wait_rounded(budget, wait, jitter, km):
    fixed = M.fixed_ms(wait_ms=wait)
    assert fixed == (20.0 if wait == 8.0 else 28.0)
    assert M.reach_km(budget, fixed, jitter) == pytest.approx(km, abs=20)


def test_half_a_frame_is_not_a_round_number():
    # 8.33 ms at 60, not 8; so the fixed work is 20.33 ms, not 20.
    assert M.frame_wait_ms(60) == pytest.approx(8.3333, abs=1e-4)
    assert M.fixed_ms() == pytest.approx(20.3333, abs=1e-4)
    # and the frame rate costs 556 km, not the spec's 530 (outside its 20 km band).
    assert M.frame_rate_cost_km() == pytest.approx(555.6, abs=0.05)
    for budget in (50, 100):
        lost = M.reach_km(budget, M.fixed_ms(fps=60), 5) - M.reach_km(budget, M.fixed_ms(fps=30), 5)
        assert lost == pytest.approx(M.frame_rate_cost_km(), abs=1e-6)


def test_the_trace_carries_the_figure_the_split_gives():
    assert M.TRACE_RTT_MS == 28.0
    assert M.rtt_ms(M.DEFAULT_DISTANCE_KM) == pytest.approx(28.0, abs=1e-9)
    assert M.DEFAULT_DISTANCE_KM == pytest.approx(511.1, abs=0.05)
    seen = {s.round_trip_ms for s in simulate() if s.round_trip_ms}
    assert seen == {28.0}
    # The spec's 530 km would read 28.3 ms on the real half frame.
    assert M.rtt_ms(530) == pytest.approx(28.28, abs=0.01)


def test_an_untuned_host_cannot_give_the_trace_figure():
    """Citrix and RDP default to 30 fps; the fixed work alone then passes 28 ms."""
    assert {v.fps for v in M.VENDOR_FRAME_RATES if v.fps} == {30}
    assert M.fixed_ms(fps=30) > M.TRACE_BUDGET_MS
    assert M.reach_km(M.TRACE_BUDGET_MS, M.fixed_ms(fps=30)) == 0.0


def test_reach_and_round_trip_are_inverses():
    for km in (0, 100, 511, 2500):
        for k in (1.2, 1.5, 2.0):
            assert M.reach_km(M.rtt_ms(km, route_factor=k), route_factor=k) == pytest.approx(km, abs=1e-6)
    # 100 km of cable is 1 ms of round trip.
    assert M.network_ms(100, route_factor=1.0) == pytest.approx(1.0)


def test_microsofts_figure_is_the_network_alone():
    assert LATENCY.microsoft_network_rtt_ms == 150
    assert LATENCY.microsoft_reach_km == 10000


def test_the_worked_question():
    w = LATENCY.worked
    assert w.distance_km == WORKED_DISTANCE_KM == 1200
    assert (w.rtt_slow_ms, w.rtt_fast_ms) == (46.667, 38.333)
    assert w.saved_ms == pytest.approx(8.333, abs=0.001)
    assert w.same_as_km == pytest.approx(555.556, abs=0.001)


def test_every_part_is_marked_and_every_budget_says_what_it_rests_on():
    assert [p.id for p in LATENCY.parts] == ["input", "render", "encode", "decode"]
    assert all(p.why for p in LATENCY.parts)
    assert all(b.basis for b in LATENCY.budgets)
    assert len(LATENCY.reach) == len(M.BUDGETS) * len(M.FRAME_RATES)


def test_the_module_is_pure():
    assert_engine_is_pure(M)


def test_the_endpoint_at_every_level():
    client = TestClient(api)
    texts = set()
    for level in LEVELS:
        body = client.get(f"/api/latency?level={level}").json()
        assert body["traceRttMs"] == 28.0
        assert body["finding"].strip() and body["caveat"].strip() and body["defaultsNote"].strip()
        texts.add(body["finding"])
    assert len(texts) == len(LEVELS)


def test_the_frontend_fixture_is_what_the_backend_serves():
    """frontend/test/latency.test.ts checks the page's arithmetic against this
    file. Regenerate with REGEN_FIXTURES=1 after a deliberate change."""
    text = json.dumps(TestClient(api).get("/api/latency").json(), indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(text, encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == text
