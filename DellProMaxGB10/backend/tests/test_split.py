"""DCI-145: split by tensor or by layer. Pins the spec's four numbers from
the engine and keeps the trace's own rate untouched."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import PAIR_TPS, simulate
from app.main import app
from app.split import (
    LAYERS,
    break_even_crossing_s,
    layer_seconds_per_token,
    layer_split_throughput,
    split_choice,
    tensor_seconds_per_token,
)
from twinkit.testing import assert_engine_is_pure


def test_layer_split_is_the_trace_rate():
    assert round(1 / layer_seconds_per_token(), 1) == 13.5 == PAIR_TPS


def test_tensor_split_at_ten_and_five_hundred_microseconds():
    assert round(1 / tensor_seconds_per_token(crossing_s=10e-6), 1) == 25.8
    assert round(1 / tensor_seconds_per_token(crossing_s=500e-6), 1) == 7.6


def test_break_even_near_199_microseconds():
    be = break_even_crossing_s()
    assert be * 1e6 == pytest.approx(199, abs=2)
    # At the break-even the two splits take the same time per token.
    assert tensor_seconds_per_token(crossing_s=be) == pytest.approx(layer_seconds_per_token())
    # Below it the tensor split wins, above it the layer split does.
    assert tensor_seconds_per_token(crossing_s=be * 0.9) < layer_seconds_per_token()
    assert tensor_seconds_per_token(crossing_s=be * 1.1) > layer_seconds_per_token()


def test_two_streams_through_the_layer_split():
    per, agg = layer_split_throughput(2)
    assert round(agg, 1) == 26.9
    assert round(per, 1) == 13.5
    # One stream is the trace; more streams than units saturate.
    assert layer_split_throughput(1)[1] == pytest.approx(1 / layer_seconds_per_token())
    assert layer_split_throughput(3)[1] == pytest.approx(layer_split_throughput(2)[1])
    with pytest.raises(ValueError):
        layer_split_throughput(0)


def test_tensor_split_crossings_are_two_per_layer():
    rows = {r.id: r for r in split_choice().rows}
    assert rows["tensor-fast"].crossings_per_token == 2 * LAYERS == 188
    assert rows["layer-one"].crossings_per_token == 2
    for r in rows.values():
        assert r.memory_ms + r.crossing_ms == pytest.approx(r.ms_per_token, abs=0.02)


def test_sweep_falls_and_crosses_the_layer_rate_at_the_break_even():
    resp = split_choice()
    rates = [p.tensor_tokens_per_second for p in resp.sweep]
    assert rates == sorted(rates, reverse=True)
    for p in resp.sweep:
        if p.crossing_us < resp.break_even_us:
            assert p.tensor_tokens_per_second >= resp.layer_tokens_per_second
        else:
            assert p.tensor_tokens_per_second <= resp.layer_tokens_per_second


def test_trace_rates_unchanged():
    assert [s.tokens_per_second for s in simulate()] == [
        0, 0, 0, 0, 54.6, 0, 0, 0, 0, 0, 13.5, 13.5
    ]


def test_copy_names_its_estimates_at_every_level():
    client = TestClient(app)
    for level in (1, 3, 5):
        body = client.get(f"/api/split?level={level}").json()
        text = body["summary"]
        assert "estimate" in text.lower()
        assert "94" in text
        assert body["layersIsEstimate"] is True
    std = client.get("/api/split?level=3").json()["summary"]
    assert "no Dell or NVIDIA source" in std


def test_split_module_is_pure():
    import app.split as split_module

    assert_engine_is_pure(split_module)
