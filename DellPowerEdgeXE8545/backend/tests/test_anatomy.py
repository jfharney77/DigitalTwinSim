"""Geometry and data invariants for the PowerEdge XE8545 block map."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import GPU_REGIONS
from app.rules import A100_URL, ANNOUNCE_URL, STH_URL, TECH_GUIDE_URL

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


def test_four_gpus_two_cpus_and_the_gpu_regions_exist():
    assert set(GPU_REGIONS) <= set(REGIONS)
    assert sum(r.kind == "gpu" for r in ANATOMY.regions) == 4
    assert sum(r.kind == "cpu" for r in ANATOMY.regions) == 2


def test_sources_are_the_pages_the_rules_cite():
    assert {s.url for s in ANATOMY.sources} == {TECH_GUIDE_URL, STH_URL, ANNOUNCE_URL, A100_URL}
