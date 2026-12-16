"""The two parallel roofs (TI-111): the ridge does not move."""

from __future__ import annotations

import json
import pathlib

import pytest

from app.main import get_memory
from app.memory import AVX_CLOCK_GHZ, TRIAD_FLOP_PER_BYTE, roof, rooflines

ROOFS = {r.id: r for r in rooflines()}
FIXTURE = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "roofline.json"

#: 0.01 to 100 FLOP/byte, 401 points, evenly spaced on the log axis.
INTENSITIES = [10 ** (k / 100) for k in range(-200, 201)]


def _at(rid: str, intensity: float, clock: float = AVX_CLOCK_GHZ) -> float:
    r = ROOFS[rid]
    return roof(r.cores, r.channels, r.mts, intensity, clock)


def test_the_ridges():
    assert ROOFS["r770"].ridge_flop_per_byte == pytest.approx(16.80, abs=0.01)
    assert ROOFS["r770ap"].ridge_flop_per_byte == pytest.approx(16.67, abs=0.01)
    assert ROOFS["mrdimm"].ridge_flop_per_byte == pytest.approx(12.12, abs=0.01)
    assert ROOFS["mrdimm"].basis == "counterfactual"


def test_the_roof_is_the_slope_then_the_flat():
    r = ROOFS["r770ap"]
    assert _at("r770ap", 1.0) == pytest.approx(r.sustained_gbps)
    assert _at("r770ap", 100.0) == pytest.approx(r.peak_gflops)
    assert _at("r770ap", r.ridge_flop_per_byte) == pytest.approx(r.peak_gflops, rel=1e-3)


def test_the_ap_is_about_one_and_a_half_times_at_every_intensity():
    ratios = [_at("r770ap", i) / _at("r770", i) for i in INTENSITIES]
    assert all(1.48 <= x <= 1.51 for x in ratios), (min(ratios), max(ratios))
    assert ratios[0] == pytest.approx(1.50)
    assert ratios[-1] == pytest.approx(1.488, abs=0.001)


def test_a_faster_r770_clock_separates_the_flats_and_not_the_slopes():
    assert _at("r770ap", 0.1) / _at("r770", 0.1, 3.0) == pytest.approx(1.5)
    assert _at("r770ap", 100) / _at("r770", 100, 3.0) == pytest.approx(0.99, abs=0.01)


def test_the_response_carries_the_roofs_beside_the_table():
    body = get_memory(level=3)
    assert body.roofline is not None
    assert [r.id for r in body.roofline.roofs] == ["r770", "r770ap", "mrdimm"]
    assert body.roofline.triad_flop_per_byte == pytest.approx(TRIAD_FLOP_PER_BYTE, abs=5e-4)
    assert "Estimates" in body.roofline.estimate_note and "clock" in body.roofline.estimate_note


def test_the_copy_is_leveled_and_quotes_the_computed_ridges():
    texts = {level: get_memory(level=level).roofline.text for level in (1, 3, 5)}
    assert len(set(texts.values())) == 3
    for figure in ("16.80", "16.67", "12.12", "1.50", "1.49"):
        assert figure in texts[3]
    assert "equal all-core clocks" in get_memory(level=3).roofline.title


def test_the_frontend_fixture_is_the_served_roofline():
    """frontend/test/roofline.test.ts draws from this file; keep it equal to
    the API. To refresh it, write ``get_memory(level=3).roofline`` there as
    JSON with ``by_alias=True``."""
    served = get_memory(level=3).roofline.model_dump(mode="json", by_alias=True)
    assert json.loads(FIXTURE.read_text()) == served
