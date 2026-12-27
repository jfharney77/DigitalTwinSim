"""Geometry and data invariants for the PowerEdge R760xs block map."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import PART_REGIONS
from app.rules import ENV_URL, MATRIX_URL, MEMORY_URL, PRODUCT_URL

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


def test_every_part_lights_real_regions():
    for ids in PART_REGIONS.values():
        assert set(ids) <= set(REGIONS)


def test_sources_are_the_dell_pages_the_rules_cite():
    assert {s.url for s in ANATOMY.sources} == {MATRIX_URL, ENV_URL, MEMORY_URL, PRODUCT_URL}
