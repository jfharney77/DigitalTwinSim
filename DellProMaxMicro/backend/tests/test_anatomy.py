"""Geometry invariants for the Pro Max Micro map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

BY_ID = {r.id: r for r in ANATOMY.regions}


def test_region_ids_unique_and_every_kind_used():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_regions_within_bounds_and_sized():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id
        assert r.description.strip(), r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            assert (a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y), (a.id, b.id)


def test_the_zones_split_the_map_in_two():
    """Everything outside lies left of everything in the chassis, so the
    boundary the twin is about is a line on the map."""
    outside = [r for r in ANATOMY.regions if r.zone == "outside"]
    chassis = [r for r in ANATOMY.regions if r.zone == "chassis"]
    assert {r.id for r in outside} == {"mains", "adapter", "devices"}
    assert max(r.x + r.w for r in outside) < min(r.x for r in chassis)


def test_both_chips_sit_between_one_intake_and_one_exhaust():
    intake, exhaust = BY_ID["intake"], BY_ID["exhaust"]
    cooling = [r for r in ANATOMY.regions if r.kind == "cooling"]
    assert len(cooling) == 2
    for chip in ("cpu", "gpu"):
        r = BY_ID[chip]
        assert intake.x + intake.w <= r.x and r.x + r.w <= exhaust.x, chip


def test_sources_cite_dell_intel_and_nvidia():
    urls = " ".join(s.url for s in ANATOMY.sources)
    assert "dell.com" in urls and "intel.com" in urls and "nvidia.com" in urls
