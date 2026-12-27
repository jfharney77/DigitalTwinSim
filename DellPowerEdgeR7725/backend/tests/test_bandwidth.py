"""TI-112: the bandwidth ceiling against the CXL traffic share."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.bandwidth import BANDWIDTH_CURVE, CXL_GBPS, DIMM_GBPS, PEAK_SHARE
from app.engine import DIMM_USABLE_GB, best_share, mixed_ceiling, simulate
from app.main import app

MARK = {m.id: m for m in BANDWIDTH_CURVE.markers}


def test_the_edges_are_one_memory_alone():
    assert mixed_ceiling(0.0, DIMM_GBPS, CXL_GBPS) == DIMM_GBPS == pytest.approx(1228.8)
    assert mixed_ceiling(1.0, DIMM_GBPS, CXL_GBPS) == CXL_GBPS == pytest.approx(128.0)
    for bad in (-0.1, 1.1):
        with pytest.raises(ValueError):
            mixed_ceiling(bad, DIMM_GBPS, CXL_GBPS)


def test_the_curve_never_exceeds_both_memories_together_and_peaks_at_best_share():
    total = DIMM_GBPS + CXL_GBPS
    values = [mixed_ceiling(i / 1000, DIMM_GBPS, CXL_GBPS) for i in range(1001)]
    assert max(values) <= total + 1e-9
    assert PEAK_SHARE == best_share(DIMM_GBPS, CXL_GBPS)
    assert mixed_ceiling(PEAK_SHARE, DIMM_GBPS, CXL_GBPS) == pytest.approx(total)
    assert all(p.ceiling_gbps <= total + 0.05 for p in BANDWIDTH_CURVE.samples)


def test_the_three_placements():
    got = {k: (m.cxl_share_percent, round(m.ceiling_gbps), m.limited_by) for k, m in MARK.items()}
    assert got == {
        "spill": (16.7, 768, "cards"),
        "tiered": (2.5, 1260, "dimms"),
        "peak": (9.4, 1357, "both"),
    }
    assert MARK["spill"].ceiling_gbps < DIMM_GBPS < MARK["tiered"].ceiling_gbps


def test_the_markers_match_the_trace():
    by_phase = {s.phase: s for s in simulate()}
    for marker, phase in (("spill", "spill"), ("tiered", "tier")):
        assert MARK[marker].cxl_share_percent == by_phase[phase].cxl_access_percent
        assert MARK[marker].mean_access_ns == by_phase[phase].mean_access_ns


def test_the_best_bandwidth_split_costs_latency_and_the_view_says_both():
    peak, tiered = MARK["peak"].mean_access_ns, MARK["tiered"].mean_access_ns
    assert (peak, tiered) == (119, 105)
    assert f"{peak} ns" in BANDWIDTH_CURVE.latency_note
    assert f"{tiered} ns" in BANDWIDTH_CURVE.latency_note


def test_the_interleave_weights_ask_for_the_peak_share():
    a, b, cxl = BANDWIDTH_CURVE.interleave_weights
    assert a == b and all(1 <= w <= 255 for w in (a, b, cxl))
    assert cxl / (a + b + cxl) == pytest.approx(PEAK_SHARE)


def test_the_largest_even_scan_at_the_peak_is_smaller_than_the_workload():
    largest = BANDWIDTH_CURVE.largest_scan_at_peak_gb
    assert largest * (1 - PEAK_SHARE) == pytest.approx(DIMM_USABLE_GB, abs=1)
    assert largest == 6625 < simulate()[-1].resident_dimm_gb + simulate()[-1].resident_cxl_gb


def test_the_response_carries_the_block_and_no_prose_promises_a_speed_up():
    client = TestClient(app)
    for level in (1, 3, 5):
        body = client.get(f"/api/memory?level={level}").json()
        block = body["bandwidthCurve"]
        assert len(block["markers"]) == 3
        notes = " ".join(v for k, v in block.items() if k.endswith("Note"))
        assert "speed-up" not in notes.lower()
