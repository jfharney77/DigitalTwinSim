"""Geometry and data invariants for the PowerEdge R6615 block map."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.product import SHOP_URL, SPEC_URL


def _count(kind: str) -> int:
    return sum(r.kind == kind for r in ANATOMY.regions)


def test_every_region_fits_the_map_and_ids_are_unique():
    assert len({r.id for r in ANATOMY.regions}) == len(ANATOMY.regions)
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_no_two_regions_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            apart = a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y
            assert apart, f"{a.id} overlaps {b.id}"


def test_the_counts_are_dells():
    """One socket, "12 DDR5 DIMM slot", "Up to 4 hot plug fans", "Up to three PCIe slots", two supplies."""
    assert {k: _count(k) for k in ("cpu", "dimm", "cooling", "riser", "power")} == {
        "cpu": 1, "dimm": 12, "cooling": 4, "riser": 3, "power": 2}


def test_sources_are_the_two_pages_read():
    assert [s.url for s in ANATOMY.sources] == [SHOP_URL, SPEC_URL]
