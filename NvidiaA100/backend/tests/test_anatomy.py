"""Geometry and data invariants for the A100 block map."""

from __future__ import annotations

from app.anatomy import ANATOMY, CUDA_CORES, TENSOR_CORES
from app.engine import REGIONS as STEP_REGIONS
from app.product import A100_URL, AMPERE_URL, PYTORCH_URL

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


def test_every_step_lights_real_regions():
    for ids in STEP_REGIONS.values():
        assert set(ids) <= set(REGIONS)


def test_unit_counts_are_the_sourced_products():
    assert (CUDA_CORES, TENSOR_CORES) == (6912, 432)


def test_sources_are_the_pages_the_product_module_cites():
    assert {s.url for s in ANATOMY.sources} == {AMPERE_URL, A100_URL, PYTORCH_URL}
