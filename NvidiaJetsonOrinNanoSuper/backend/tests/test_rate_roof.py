"""The memory ceiling drawn beside the GPU-clock line (TI-041)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import (
    MODE,
    MODES,
    SMALL_WEIGHTS_GB,
    mode_table,
    rate_roof,
    simulate,
    token_ceiling,
    token_rate,
)
from app.main import app


def test_ceiling_is_bandwidth_over_the_weights():
    assert token_ceiling(MODE["super-15w"]) == 34.1
    assert token_ceiling(MODE["super-25w"]) == 51.2


def test_changing_the_gpu_clock_leaves_the_ceiling_unchanged():
    for mode in MODES:
        faster = mode.model_copy(update={"gpu_max_mhz": mode.gpu_max_mhz * 2})
        assert token_ceiling(faster) == token_ceiling(mode)


def test_the_25w_and_maxn_rows_have_equal_ceilings():
    assert token_ceiling(MODE["super-25w"]) == token_ceiling(MODE["super-maxn"])


def test_a_4_gb_model_halves_every_ceiling():
    for mode in MODES:
        assert token_ceiling(mode, 4.0) == pytest.approx(token_ceiling(mode, 2.0) / 2, abs=0.1)


def test_both_published_points_lie_below_their_ceilings():
    measured = [r for r in rate_roof().rows if r.measured_tok_s is not None]
    assert [r.mode_id for r in measured] == ["super-15w", "super-maxn"]
    for row in measured:
        assert row.measured_tok_s < row.ceiling_tok_s < row.ceiling_small_tok_s
    assert [round(r.measured_tok_s / r.ceiling_tok_s, 2) for r in measured] == [0.81, 0.84]


def test_the_two_methods_disagree_at_25w_only():
    rows = {r.mode_id: r for r in rate_roof().rows}
    row = rows["super-25w"]
    assert row.measured_tok_s is None
    assert (row.gpu_line_tok_s, row.memory_ruled_tok_s) == (39.2, 43.1)
    assert row.gpu_line_tok_s == token_rate(MODE["super-25w"])
    assert all(rows[i].memory_ruled_tok_s is None for i in ("super-15w", "super-maxn"))
    assert rate_roof().smaller_weights_gb == SMALL_WEIGHTS_GB


def test_the_response_carries_the_ceilings_and_the_trace_does_not():
    client = TestClient(app)
    body = client.get("/api/powermode").json()
    assert [m["ceilingTokS"] for m in body["modes"]] == [m.ceiling_tok_s for m in mode_table()]
    assert body["rateRoof"]["weightsGb"] == 2.0
    assert "ceilingTokS" not in body["trace"][0]
    assert [s["tokensPerSecond"] for s in body["trace"]] == [s.tokens_per_second for s in simulate()]
    failing = client.get("/api/powermode?scenario=model-does-not-fit").json()
    assert failing["rateRoof"] is None


def test_the_caption_is_leveled():
    client = TestClient(app)
    captions = {
        level: client.get(f"/api/powermode?level={level}").json()["rateRoof"]["caption"]
        for level in (1, 3, 5)
    }
    assert len(set(captions.values())) == 3
    for text in captions.values():
        assert "39" in text and "43" in text
