"""DCI-164: the context that fits beside the weights. Pins the closed forms,
and that serving it leaves the trace alone."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import context
from app.context import (
    CONTEXT_RESPONSE,
    HEADROOM_BYTES,
    RESERVE_BYTES,
    bank_max_context,
    decode_rate,
    kv_bytes,
    max_context,
)
from app.engine import simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

FULL = dict(global_layers=48)


def test_module_is_pure():
    assert_engine_is_pure(context)


def test_bytes_per_token_and_the_pinned_capacities():
    assert kv_bytes(1, **FULL) == 196_608
    assert HEADROOM_BYTES == 3_000_000_000
    assert max_context(HEADROOM_BYTES, **FULL) == 15_258
    assert max_context(HEADROOM_BYTES - RESERVE_BYTES, **FULL) == 12_715
    assert max_context(HEADROOM_BYTES) == 36_459
    assert max_context(HEADROOM_BYTES - RESERVE_BYTES) == 26_286
    assert max_context(HEADROOM_BYTES, bytes_per_elem=1) == 97_494


def test_max_context_is_the_last_length_that_fits():
    for kw in ({}, FULL, {"bytes_per_elem": 1}):
        t = max_context(HEADROOM_BYTES, **kw)
        assert kv_bytes(t, **kw) <= HEADROOM_BYTES < kv_bytes(t + 1, **kw)
    assert max_context(0) == 0


def test_cache_growth_is_linear_with_the_stated_slopes():
    for t in (8192, 9000, 20_000, 100_000):
        assert kv_bytes(t + 1) - kv_bytes(t) == 12 * 4096
    for t in (0, 1, 8191, 8192, 100_000):
        assert kv_bytes(t + 1, **FULL) - kv_bytes(t, **FULL) == 196_608
        assert kv_bytes(t, **FULL) == t * 196_608


def test_decode_table():
    assert decode_rate(0) == 22
    table = {2048: 21.1, 8192: 18.8, 16_384: 18.2, 32_768: 17.0}
    for tokens, tps in table.items():
        assert round(decode_rate(tokens), 1) == tps, tokens
    rates = [decode_rate(t) for t in context.CONTEXT_LENGTHS]
    assert rates == sorted(rates, reverse=True)


def test_an_even_split_matches_the_pooled_figure():
    for mode, kw in (("full", FULL), ("chunked", {})):
        for bits in (16, 8):
            most, _ = bank_max_context(mode, bits, 24)
            assert most == max_context(HEADROOM_BYTES, bytes_per_elem=bits // 8, **kw)


def test_an_uneven_split_fills_the_heavier_bank_first():
    most, first = bank_max_context("chunked", 16, 25)
    assert first == "npu-1"
    assert most < 3000
    assert bank_max_context("chunked", 16, 24)[0] == 36_459


def test_a_context_that_does_not_fit_is_refused_with_no_rate():
    refused = [c for c in CONTEXT_RESPONSE.cases if not c.fits]
    assert refused
    for case in CONTEXT_RESPONSE.cases:
        assert case.fits == all(b.fits for b in case.banks)
        assert (case.tokens_per_second is None) == (not case.fits)
        if not case.fits:
            assert "evict or refuse" in case.message
    for mode in CONTEXT_RESPONSE.modes:
        for case in CONTEXT_RESPONSE.cases:
            if (case.cache_mode, case.kv_bits, case.npu1_layers) == (
                mode.cache_mode, mode.kv_bits, mode.npu1_layers
            ):
                assert case.fits == (case.context_tokens <= mode.max_tokens)


def test_endpoint_is_leveled_and_leaves_the_trace_alone():
    client = TestClient(app)
    before = client.get("/api/inference").json()
    plain = client.get("/api/context?level=1").json()
    expert = client.get("/api/context?level=5").json()
    assert len(plain["intro"]) > len(expert["intro"])
    assert plain["modes"][0]["maxTokens"] == expert["modes"][0]["maxTokens"] == 15_258
    assert plain["cases"][0]["npu1Layers"] == 24
    assert client.get("/api/inference").json() == before
    assert [s.tokens_per_second for s in simulate()][5] == 22
