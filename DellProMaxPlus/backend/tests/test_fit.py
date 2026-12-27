"""TI-015: size per weight against the card's memory."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.context import RESERVE_BYTES, kv_bytes
from app.engine import MODEL_GB
from app.fit import BITS_USED, CACHE_GB, FIT_RESPONSE, max_params, weights_gb
from app.main import app

client = TestClient(app)


def test_the_bits_used_reproduce_the_model_size():
    assert abs(weights_gb(109e9, BITS_USED) - MODEL_GB) < 1


def test_dells_ceiling_does_not_fit_at_four_and_a_half_bits():
    assert weights_gb(120e9, 4.5) > 64
    assert weights_gb(120e9, 4.25) == pytest.approx(63.75)
    assert 64 - weights_gb(120e9, 4.25) < RESERVE_BYTES / 1e9


def test_the_table():
    rows = {r.bits: r for r in FIT_RESPONSE.rows}
    assert [rows[b].gb_109 for b in (4.0, 4.25, 4.5)] == [54.5, 57.91, 61.31]
    assert [rows[b].gb_120 for b in (4.0, 4.25, 4.5)] == [60.0, 63.75, 67.5]
    assert [rows[b].fits_120 for b in (4.0, 4.25, 4.5, 6.25, 16.0)] == [True, True, False, False, False]
    assert [rows[b].fits_109 for b in (4.0, 4.25, 4.5, 6.25, 16.0)] == [True, True, True, False, False]
    assert [r.bits for r in FIT_RESPONSE.rows if r.used] == [BITS_USED]


def test_largest_model_leaves_room_for_the_runtime_and_the_cache():
    assert CACHE_GB == kv_bytes(8192) / 1e9
    for row in FIT_RESPONSE.rows:
        n = max_params(row.bits)
        assert weights_gb(n, row.bits) + 0.5 + CACHE_GB == pytest.approx(64)
        assert row.largest_billion == round(n / 1e9, 1)
    assert max_params(4.5) > 109e9  # agrees with the trace: 109B runs
    assert max_params(4.25) < 120e9


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


CEILING = re.compile(r"(?<![\d.,])120(B\b|[ -]billion)")


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_nothing_says_120b_fits_without_the_bits_and_the_reserve(level):
    paths = [
        r.path for r in app.routes
        if r.path.startswith("/api/") and "GET" in getattr(r, "methods", ()) and "{" not in r.path
        # The shared photo-comparison routes serve an image and the comparison
        # tool's verdicts, not this twin's prose (static_dispatch.UNPINNED).
        and not r.path.startswith("/api/photo-compare/")
    ]
    assert "/api/fit" in paths
    found = 0
    for path in paths:
        for text in _strings(client.get(f"{path}?level={level}").json()):
            if not CEILING.search(text) or text.startswith("http"):
                continue
            if text.startswith("Dell: Reimagining AI"):
                continue  # a source's title, quoting Dell
            found += 1
            assert re.search(r"\b4\.\d+[ -]bits?", text), f"{path}: no bits in {text}"
            assert re.search(r"0\.5 GB|half a gigabyte", text), f"{path}: no reserve in {text}"
    assert found
