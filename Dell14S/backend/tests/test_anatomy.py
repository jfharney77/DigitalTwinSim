"""Geometry and data invariants for the schematic."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

BY_ID = {r.id: r for r in ANATOMY.regions}


def test_ids_unique_bounds_and_no_overlap():
    rs = ANATOMY.regions
    assert len({r.id for r in rs}) == len(rs)
    for i, a in enumerate(rs):
        assert a.w > 0 and a.h > 0 and a.description.strip(), a.id
        assert 0 <= a.x and a.x + a.w <= ANATOMY.width, a.id
        assert 0 <= a.y and a.y + a.h <= ANATOMY.height, a.id
        for b in rs[i + 1:]:
            assert (a.x + a.w <= b.x or b.x + b.w <= a.x
                    or a.y + a.h <= b.y or b.y + b.h <= a.y), f"{a.id} overlaps {b.id}"


def test_every_kind_is_drawn():
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_the_battery_is_the_biggest_thing_drawn():
    battery = BY_ID["battery"]
    assert all(r.w * r.h < battery.w * battery.h for r in ANATOMY.regions if r.id != "battery")


def test_stats_and_sources_name_dell():
    assert ANATOMY.sources and ANATOMY.stats and ANATOMY.overview.strip()
    for s in ANATOMY.stats:
        assert "Dell" in s.label, s.label
