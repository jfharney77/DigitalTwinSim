"""Geometry/data invariants for the PowerEdge XR5610 block map."""

from typing import get_args

from app.anatomy import ANATOMY, OPEN_QUESTIONS
from app.engine import PART_REGIONS
from app.models import RegionKind

BOXES = {r.id: r for r in ANATOMY.regions}


def test_regions_unique_in_bounds_and_disjoint():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))
    rs = ANATOMY.regions
    for r in rs:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width and 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id
        assert r.description.strip()
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            assert (a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y), (a.id, b.id)


def test_kinds_and_counts():
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))
    assert sum(r.kind == "cpu" for r in ANATOMY.regions) == 1
    assert sum(r.kind == "gpu" for r in ANATOMY.regions) == 2
    assert sum(r.kind == "power" for r in ANATOMY.regions) == 2


def test_every_part_kind_maps_to_real_regions():
    for regions in PART_REGIONS.values():
        assert set(regions) <= set(BOXES)


def test_both_generation_statements_are_an_open_question():
    text = " ".join(OPEN_QUESTIONS)
    assert "4th Generation" in text and "5th Generation" in text and "picks neither" in text
