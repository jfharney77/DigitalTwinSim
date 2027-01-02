"""Which reading of two sockets the twin serves (DCI-220, IMP-403).

Every DIMM access is counted as local, the first-touch case the twin tells.
The README also gives the figures for a program that interleaves its memory
over both sockets, with the R960's rule (half of an interleaved pool on the
other socket) and its illustrative ratio of 1.7. Both are held here.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.engine import CXL_NS, DIMM_NS, simulate
from twinkit import numa

README = Path(__file__).parents[2] / "README.md"
REMOTE_RATIO = 1.7


def _interleaved_ns(cxl_share: float) -> float:
    dimm = 1 - cxl_share
    return float(numa.mean_cost(
        {numa.NEAR: dimm / 2, numa.FAR: dimm / 2, "cxl": cxl_share},
        {numa.NEAR: numa.Tier("near", DIMM_NS),
         numa.FAR: numa.Tier("far", DIMM_NS * REMOTE_RATIO),
         "cxl": numa.Tier("cxl", CXL_NS)},
    ))


def test_the_served_latencies_are_the_first_touch_case():
    by_phase = {s.phase: s for s in simulate()}
    assert by_phase["spill"].mean_access_ns == 133
    assert by_phase["tier"].mean_access_ns == 105


@pytest.mark.parametrize("share,ns", [(0.0, 135.0), (1 / 6, 162.5), (0.025, 139.1)])
def test_the_interleaved_figures_in_the_readme_are_worked_out(share, ns):
    assert _interleaved_ns(share) == pytest.approx(ns, abs=0.05)
    assert f"{ns:g}" in README.read_text()


def test_tiering_lowers_the_mean_either_way():
    assert _interleaved_ns(0.025) < _interleaved_ns(1 / 6)
