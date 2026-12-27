"""The slow-path planner (TI-065): a shape with a break-even."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app import engine, slowpath
from app.main import app
from twinkit.testing import assert_engine_is_pure

WIRE = [wire for _, _, wire in slowpath.FRAMES]


def test_the_worked_case():
    assert slowpath.packets_per_second(1_538) == pytest.approx(32.5e6, rel=1e-3)
    assert slowpath.free_cores() == 11
    assert slowpath.arm_capacity() == pytest.approx(550_000)
    assert slowpath.break_even_packets(1_538) == pytest.approx(59.1, abs=0.05)
    assert slowpath.new_flows_per_second(1_538, 1_000_000) == pytest.approx(32.5, abs=0.05)


def test_one_packet_per_flow_is_all_slow_path():
    assert slowpath.slow_path_share(1) == 1
    for wire in WIRE:
        assert slowpath.new_flows_per_second(wire, 1) == slowpath.packets_per_second(wire)


def test_a_flow_has_at_least_one_packet():
    for fn in (slowpath.new_flows_per_second, slowpath.delivered_bps):
        with pytest.raises(ValueError):
            fn(1_538, 0)
    with pytest.raises(ValueError):
        slowpath.slow_path_share(0)


@pytest.mark.parametrize("wire", WIRE)
def test_delivered_never_exceeds_line_rate_and_is_monotonic(wire):
    rates = [slowpath.delivered_bps(wire, n) for n in range(1, 3_000)]
    assert all(r <= slowpath.LINE_RATE_BPS for r in rates)
    assert all(a <= b for a, b in zip(rates, rates[1:]))
    assert rates[-1] == slowpath.LINE_RATE_BPS


@pytest.mark.parametrize("wire", WIRE)
def test_at_break_even_cores_needed_equals_cores_free(wire):
    edge = slowpath.break_even_packets(wire)
    assert math.isclose(slowpath.cores_needed(wire, edge), slowpath.free_cores())
    assert math.isclose(slowpath.delivered_bps(wire, edge), slowpath.LINE_RATE_BPS)


def test_free_cores_follow_the_task_ledger(monkeypatch):
    before = slowpath.free_cores()
    monkeypatch.setattr(
        engine, "_TASK_SPECS",
        engine._TASK_SPECS + (("extra", "Another agent", 3, False),),
    )
    assert slowpath.free_cores() == before - 3
    assert slowpath.response().free_cores == before - 3


def test_the_trace_counts_the_same_busy_cores():
    assert slowpath.busy_cores() == max(s.dpu_arm_cores_busy for s in engine.simulate())


def test_the_module_is_pure():
    assert_engine_is_pure(slowpath, also_ban=("random",))


def test_the_route_serves_every_slider_position_at_every_level():
    client = TestClient(app)
    texts = set()
    for level in (1, 3, 5):
        body = client.get(f"/api/slowpath?level={level}").json()
        texts.add(body["explain"])
        assert [f["wireBytes"] for f in body["frames"]] == WIRE
        for frame in body["frames"]:
            assert [p["packetsPerFlow"] for p in frame["points"]] == list(
                slowpath.PACKETS_PER_FLOW
            )
    assert len(texts) == 3
