"""The decode-time model (DCI-343, app/decode.py) against a second
implementation, ``tools/jetson_decode_fit.py``, which imports nothing from
the twin and fits by search where the backend solves and clamps.

The catalog item's own figures are pinned here beside the ones the twin
serves, so the difference between them is on the page: the item took 1.6 GB
of weights, and the weight files read on 2026-12-19 are 1.81 GB.
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.decode as d
from app.engine import MODE, memory_bandwidth_gb_s, simulate, token_rate
from app.leveling import resolve
from app.main import app
from twinkit.testing import assert_engine_is_pure

_TOOL = Path(__file__).resolve().parents[3] / "tools" / "jetson_decode_fit.py"
_spec = importlib.util.spec_from_file_location("jetson_decode_fit", _TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

LOW, HIGH, MAXN, ORIGINAL = (
    MODE["super-15w"], MODE["super-25w"], MODE["super-maxn"], MODE["original-15w"],
)


def _rate(mode, bytes_gb, context=0):
    g, h = d.fit_gh(bytes_gb)
    return 1.0 / d.token_seconds(mode, bytes_gb + d.kv_gb(context), g, h)


# --- the two implementations ----------------------------------------------------


def test_the_tool_shares_no_code_with_the_twin():
    tree = ast.parse(_TOOL.read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "functools", "math"}


def test_the_module_is_as_pure_as_the_engine():
    assert_engine_is_pure(d, also_ban=("random",))


def test_both_type_the_same_inputs():
    for mode_id, (memory, gpu, cpu) in tool.ROWS.items():
        mode = MODE[mode_id]
        assert (mode.memory_max_mhz, mode.gpu_max_mhz, mode.cpu_max_mhz) == (memory, gpu, cpu)
        assert tool.bandwidth(memory) == pytest.approx(memory_bandwidth_gb_s(mode))
    assert dict(d.POINTS) == tool.PUBLISHED
    assert d.WEIGHT_FILE_BYTES == tool.WEIGHT_FILE_BYTES
    assert d.KV_BYTES_PER_CTX_TOKEN == tool.KV_BYTES_PER_CONTEXT_TOKEN == 114_688
    assert d.RESIDUAL_LIMIT == tool.RESIDUAL_LIMIT
    watts = {s.phase: s.module_watts for s in simulate()}
    assert tool.WATTS == {"super-15w": watts["low"], "super-25w": watts["high"]}


@pytest.mark.parametrize("bytes_gb", [1.3, 1.45, 1.6, d.WEIGHT_FILE_GB, 2.0, 2.4])
def test_the_fits_agree(bytes_gb):
    g, h = d.fit_gh(bytes_gb)
    tg, th = tool.fit(bytes_gb)
    assert g == pytest.approx(tg, abs=2e-4)
    assert h == pytest.approx(th, abs=2e-4)
    theirs = tool.rates(bytes_gb, tg, th)
    for mode_id in tool.ROWS:
        assert _rate(MODE[mode_id], bytes_gb) == pytest.approx(theirs[mode_id], abs=1e-3)
    ours = d.residuals(bytes_gb, g, h)
    assert ours[0] == pytest.approx(tool.residuals(bytes_gb, tg, th)["original-15w"], abs=1e-5)
    assert ours[1] == pytest.approx(tool.residuals(bytes_gb, tg, th)["super-maxn"], abs=1e-5)


def test_the_exact_fit_bytes_agree():
    assert d.exact_fit_gb() == pytest.approx(tool.exact_fit_gb(), abs=1e-6)
    assert d.exact_fit_gb() == pytest.approx(1.371, abs=0.001)


def test_the_envelopes_agree():
    theirs = tool.envelope()
    kept = d.envelope()
    assert kept[0] == pytest.approx(theirs["low_gb"], abs=1e-6)
    # The tool steps in 0.02 GB and the twin in 0.001 GB.
    assert theirs["high_gb"] <= kept[-1] < theirs["high_gb"] + 0.02
    spread = [_rate(HIGH, b) for b in kept]
    assert min(spread) == pytest.approx(theirs["super-25w"][0], abs=0.01)
    assert max(spread) == pytest.approx(theirs["super-25w"][1], abs=0.02)


def test_the_shapley_shares_agree():
    for before, after in (("super-15w", "super-25w"), ("original-15w", "super-maxn")):
        for bytes_gb in (d.SPEC_WEIGHT_GB, d.WEIGHT_FILE_GB):
            g, _ = d.fit_gh(bytes_gb)
            split = d.shapley_split(MODE[before], MODE[after], bytes_gb, g)
            memory, gpu = tool.shapley(before, after, bytes_gb, tool.fit(bytes_gb)[0])
            assert split.memory_share == pytest.approx(memory, abs=2e-4)
            assert split.gpu_share == pytest.approx(gpu, abs=2e-4)


def test_the_overlapped_variants_agree():
    bytes_gb, g = d.overlapped_fit()
    their_bytes, their_g = tool.overlapped_fit()
    assert (bytes_gb, g) == pytest.approx((their_bytes, their_g))
    for mode_id in ("super-15w", "super-25w"):
        ours = d.token_seconds(MODE[mode_id], bytes_gb, g, 0.0, overlapped=True)
        assert ours == pytest.approx(tool.token_seconds(mode_id, their_bytes, their_g, 0.0, True))


def test_the_context_tables_agree():
    g, h = tool.fit(d.WEIGHT_FILE_GB)
    theirs = {row["context"]: row for row in tool.context_table(d.WEIGHT_FILE_GB, g, h)}
    for row in d.decode_report().contexts:
        for mode_id, rate in row.rates.items():
            assert rate == pytest.approx(theirs[row.context][mode_id], abs=0.06)


# --- what the fit says -----------------------------------------------------------


def test_the_central_fit_holds_both_published_points_within_one_percent():
    g, h = d.fit_gh(d.WEIGHT_FILE_GB)
    res = d.residuals(d.WEIGHT_FILE_GB, g, h)
    assert all(abs(r) < 0.01 for r in res)
    assert res == pytest.approx([0.0075, -0.0078], abs=0.0002)
    assert g == pytest.approx(5.842, abs=0.002) and h == 0.0


def test_both_clocks_rise_by_one_and_a_half():
    assert HIGH.memory_max_mhz / LOW.memory_max_mhz == pytest.approx(1.4998, abs=1e-4)
    assert HIGH.gpu_max_mhz / LOW.gpu_max_mhz == 1.5
    assert HIGH.cpu_max_mhz < LOW.cpu_max_mhz


def test_the_ratio_is_one_and_a_half_whatever_the_split():
    """THE result. With no processor term both terms shrink by the same
    factor, so the ratio does not depend on how the time is divided."""
    for bytes_gb in d.envelope()[::40] + [d.SPEC_WEIGHT_GB, d.WEIGHT_FILE_GB]:
        assert _rate(HIGH, bytes_gb) / _rate(LOW, bytes_gb) == pytest.approx(1.50, abs=0.001)
    report = d.decode_report()
    assert report.ratio_model == pytest.approx(1.50, abs=0.01)
    assert report.ratio_line == pytest.approx(1.415, abs=0.001)
    # Nor on the context length.
    for n in (0, 1024, 8192):
        ratio = _rate(HIGH, d.WEIGHT_FILE_GB, n) / _rate(LOW, d.WEIGHT_FILE_GB, n)
        assert ratio == pytest.approx(1.50, abs=0.001)


def test_the_25_w_prediction_spans_less_than_one_token_per_second():
    """The self-check: if a source update widens this, the two published
    points no longer pin the model and the report must say so."""
    spread = [_rate(HIGH, b) for b in d.envelope()]
    assert max(spread) - min(spread) < 1.0, "the published points no longer pin the 25 W rate"
    assert (round(min(spread), 1), round(max(spread), 1)) == (41.2, 41.8)
    row = {r.mode_id: r for r in d.decode_report().rows}["super-25w"]
    assert (row.rate_low, row.rate, row.rate_high) == (41.2, 41.6, 41.8)
    assert row.gpu_line_tok_s == token_rate(HIGH) == 39.2


def test_the_processor_term_is_near_zero():
    for bytes_gb in d.envelope()[::40]:
        assert d.fit_gh(bytes_gb)[1] == pytest.approx(0.0, abs=1e-9)
    # Below the exact fit the processor term is positive, and small.
    g, h = d.fit_gh(1.3)
    assert h > 0
    assert 1000 * h / HIGH.cpu_max_mhz < 0.5
    assert _rate(HIGH, 1.3) == pytest.approx(41.0, abs=0.05)


def test_the_bytes_the_two_points_imply_are_fewer_than_the_weight_files():
    assert d.exact_fit_gb() < d.SPEC_WEIGHT_GB < d.WEIGHT_FILE_GB
    assert d.WEIGHT_FILE_GB / d.exact_fit_gb() == pytest.approx(1.32, abs=0.01)
    # The trace's 2.0 GB ledger figure is outside the admitted fits.
    assert not d.admitted(2.0)
    assert d.admitted(d.WEIGHT_FILE_GB) and d.admitted(d.SPEC_WEIGHT_GB)


def test_the_overlapped_variant_keeps_the_ratio():
    report = d.decode_report()
    assert report.overlapped_ratio == pytest.approx(1.50, abs=0.015)
    assert report.overlapped_rate_25w == 40.7
    assert report.overlapped_bytes_gb == pytest.approx(2.375, abs=0.001)


def test_rates_fall_with_context_and_the_cache_arithmetic():
    assert d.KV_BYTES_PER_CTX_TOKEN == 2 * 28 * 8 * 128 * 2
    assert d.kv_gb(8192) == pytest.approx(0.9395, abs=1e-4)
    for mode in (LOW, HIGH, MAXN):
        series = [_rate(mode, d.WEIGHT_FILE_GB, n) for n in (0, 512, 1024, 4096, 8192)]
        assert series == sorted(series, reverse=True) and len(set(series)) == 5
    table = {row.context: row.rates for row in d.decode_report().contexts}
    assert table[0] == {"super-15w": 27.8, "super-25w": 41.6, "super-maxn": 42.8}
    assert table[8192] == {"super-15w": 20.1, "super-25w": 30.1, "super-maxn": 30.7}


def test_shapley_shares_sum_to_one_and_memory_is_the_larger():
    for split in d.decode_report().splits:
        assert split.memory_share + split.gpu_share == pytest.approx(1.0)
        assert split.memory_share > split.gpu_share > 0
    low_high, original_maxn = d.decode_report().splits
    assert (low_high.memory_share, low_high.gpu_share) == pytest.approx((0.73, 0.27), abs=0.005)
    assert original_maxn.memory_share == pytest.approx(0.71, abs=0.005)
    assert original_maxn.gain == pytest.approx(1.532, abs=0.001)


def test_energy_per_token():
    report = d.decode_report()
    rows = {r.mode_id: r for r in report.rows}
    assert rows["super-15w"].joules_per_token == 0.522
    assert rows["super-25w"].joules_per_token == 0.576
    assert rows["super-maxn"].joules_per_token is None
    # The watt ratio over the rate ratio: 24.0 / 14.5 / 1.50.
    assert report.energy_premium_model == pytest.approx(24.0 / 14.5 / 1.4998 - 1, abs=0.001)
    assert report.energy_premium_model == pytest.approx(0.104, abs=0.001)
    assert report.energy_premium_line == pytest.approx(0.170, abs=0.001)


def test_each_row_sums_its_terms():
    for row in d.decode_report().rows:
        assert row.memory_ms + row.gpu_ms + row.cpu_ms == pytest.approx(row.total_ms, abs=0.011)
        assert row.rate == pytest.approx(1000 / row.total_ms, abs=0.05)
        assert row.rate_low <= row.rate <= row.rate_high


def test_the_fit_takes_a_third_point():
    points = d.POINTS + (("super-25w", 41.0),)
    g, h = d.fit_gh(d.WEIGHT_FILE_GB, points)
    assert g > 0 and h >= 0
    assert len(d.residuals(d.WEIGHT_FILE_GB, g, h, points)) == 3


def test_table_4_gains_against_the_models_range():
    low = MAXN.memory_max_mhz / ORIGINAL.memory_max_mhz
    high = MAXN.gpu_max_mhz / ORIGINAL.gpu_max_mhz
    assert (round(low, 2), round(high, 2)) == (1.50, 1.63)
    gains = {name: b / a for name, (a, b) in tool.TABLE_4_GAINS.items()}
    outside = sorted(n for n, g in gains.items() if not low - 0.005 <= g <= high + 0.005)
    assert outside == ["Gemma 2 9B", "Llama 3.1 8B"]


# --- the catalog item's figures, beside the twin's --------------------------------


def test_the_catalog_items_figures_at_its_own_weights():
    """DCI-343 took 1.6 GB of weights and 68 and 102 GB/s. On the engine's
    68.3 and 102.4 GB/s, and by least squares on relative time, its
    figures come out as below. The twin serves the 1.81 GB fit."""
    g, h = d.fit_gh(d.SPEC_WEIGHT_GB)
    assert h == 0.0
    assert g == pytest.approx(7.82, abs=0.01)             # the item: about 7.80
    assert _rate(HIGH, d.SPEC_WEIGHT_GB) == pytest.approx(41.4, abs=0.05)   # the item: 41.3
    assert _rate(LOW, d.SPEC_WEIGHT_GB) == pytest.approx(27.6, abs=0.05)    # the item: 27.6
    assert _rate(MAXN, d.SPEC_WEIGHT_GB) == pytest.approx(42.9, abs=0.05)   # the item: 42.9
    assert d.exact_fit_gb() == pytest.approx(1.37, abs=0.005)               # the item: 1.37
    split = d.shapley_split(LOW, HIGH, d.SPEC_WEIGHT_GB, g)
    assert split.memory_share == pytest.approx(0.65, abs=0.006)             # the item: 65%
    # Context table at 1.6 GB: the item's 23.2 / 34.7 / 35.8 at 4,096.
    assert _rate(LOW, d.SPEC_WEIGHT_GB, 4096) == pytest.approx(23.2, abs=0.05)
    assert _rate(HIGH, d.SPEC_WEIGHT_GB, 4096) == pytest.approx(34.8, abs=0.05)
    assert _rate(MAXN, d.SPEC_WEIGHT_GB, 4096) == pytest.approx(35.9, abs=0.05)
    # Energy: the item's 11% divides the model's 25 W rate into the
    # published 15 W rate. Model against model it is 10.4% at any weights.
    assert 24.0 / 41.3 / (14.5 / 27.7) - 1 == pytest.approx(0.11, abs=0.002)


# --- the trace is untouched, and the endpoint --------------------------------------


def test_the_trace_still_uses_the_line():
    rates = {s.phase: s.tokens_per_second for s in simulate()}
    assert rates["high"] == 39.2 and rates["low"] == 27.7
    assert token_rate(HIGH) == 39.2


def test_the_endpoint_is_leveled_and_says_it_is_an_estimate():
    client = TestClient(app)
    body = client.get("/api/decode").json()
    assert body == d.decode_report().model_dump(by_alias=True, mode="json")
    assert [r["modeId"] for r in body["rows"]] == list(d.REPORT_ROWS)
    assert "1.37 GB" in body["tension"] and "cannot tell" in body["tension"]
    assert "estimate" in body["caption"] and "39.2" in body["caption"]
    assert len(body["sources"]) == 3
    texts = {level: client.get(f"/api/decode?level={level}").json() for level in range(1, 6)}
    for field in ("title", "caption", "tension"):
        assert len({texts[level][field] for level in texts}) == 5
        assert len(texts[1][field]) > len(texts[5][field])
    numbers = {k: v for k, v in body.items() if k not in ("title", "caption", "tension")}
    for level in texts:
        assert {k: v for k, v in texts[level].items() if k in numbers} == numbers


def test_the_caption_quotes_what_the_report_computes():
    report = d.decode_report()
    rows = {r.mode_id: r for r in report.rows}
    standard = resolve(report.caption, 3)
    technical = resolve(report.caption, 4)
    for text in (f"{rows['super-25w'].rate}", f"{rows['super-15w'].rate}",
                 f"{rows['super-25w'].rate_low} to {rows['super-25w'].rate_high}",
                 f"{report.overlapped_rate_25w}", "73%", "27%"):
        assert text in standard, text
    for text in ("26.48 + 9.55 = 36.03", "17.66 + 6.36 = 24.02", "1.371 to 1.933",
                 "+10.4%", "+17.0%", "2.375 GB"):
        assert text in technical, text
