"""Geometry and data invariants for the PowerEdge R7715 block map."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.menu import AMD_SERIES_URL, ISM_URL, PRODUCT_URL

REGIONS = {r.id: r for r in ANATOMY.regions}


def test_every_region_fits_the_map_and_ids_are_unique():
    assert len(REGIONS) == len(ANATOMY.regions)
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


def test_one_processor_two_dimm_banks_and_its_cooling():
    assert [r.id for r in ANATOMY.regions if r.kind == "cpu"] == ["cpu"]
    assert [r.id for r in ANATOMY.regions if r.kind == "dimm"] == ["dimms-a", "dimms-b"]
    assert {r.id for r in ANATOMY.regions if r.kind == "cooling"} == {"fans", "heatsink"}
    assert "240" in REGIONS["heatsink"].description and "$851.96" in REGIONS["heatsink"].description


def test_the_overview_quotes_the_computed_crossovers():
    assert "$15" in ANATOMY.overview and "$268" in ANATOMY.overview and "$12,600" in ANATOMY.overview


def test_sources_say_which_were_opened():
    assert [s.url for s in ANATOMY.sources] == [PRODUCT_URL, AMD_SERIES_URL, ISM_URL]
    assert "not opened" in ANATOMY.sources[2].label
    assert any("quoted, not re-read" in s.value for s in ANATOMY.stats)
