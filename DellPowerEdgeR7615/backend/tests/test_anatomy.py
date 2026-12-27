"""Geometry and data invariants for the PowerEdge R7615 block map."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.rules import CHANNELS, CPU_MAX_MTS, GPU_KIT_URL, GUIDELINES_URL, MEMORY_URL, PRODUCT_URL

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


def test_one_dimm_slot_per_channel():
    dimms = [r for r in ANATOMY.regions if r.kind == "dimm"]
    assert len(dimms) == CHANNELS == 12
    assert all(str(CPU_MAX_MTS) in d.description for d in dimms)


def test_one_processor_and_four_risers():
    assert [r.id for r in ANATOMY.regions if r.kind == "cpu"] == ["cpu"]
    assert [r.id for r in ANATOMY.regions if r.kind == "riser"] == ["riser1", "riser2", "riser3", "riser4"]


def test_sources_are_the_dell_pages_the_rules_cite():
    assert {s.url for s in ANATOMY.sources} == {PRODUCT_URL, MEMORY_URL, GUIDELINES_URL, GPU_KIT_URL}
    assert all(s.url.startswith("https://www.dell.com/") for s in ANATOMY.sources)
