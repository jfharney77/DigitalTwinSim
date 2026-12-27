"""Geometry of the T360 map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import CHASSIS_KINDS, RegionKind

R = ANATOMY.regions


def _kind(k):
    return [r for r in R if r.kind == k]


def test_ids_unique_and_every_kind_used():
    assert len({r.id for r in R}) == len(R)
    assert {r.kind for r in R} == set(get_args(RegionKind))


def test_regions_in_bounds_and_apart():
    for i, a in enumerate(R):
        assert a.w > 0 and a.h > 0
        assert a.x >= 0 and a.y >= 0 and a.x + a.w <= ANATOMY.width and a.y + a.h <= ANATOMY.height, a.id
        for b in R[i + 1:]:
            assert a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y, (a.id, b.id)


def test_counts_match_the_product():
    assert len(_kind("cpu")) == 1
    assert len(_kind("memory")) == 4
    assert len(_kind("expansion")) == 4
    assert len(_kind("power")) == 2
    assert {r.id for r in _kind("cooling")} == {"fan-system", "fan-card"}


def test_only_the_room_and_the_socket_are_outside_and_drives_are_in_front():
    outside = [r for r in R if r.kind not in CHASSIS_KINDS]
    assert {r.kind for r in outside} == {"room", "outlet"}
    bay = _kind("storage")[0]
    assert all(bay.x <= r.x for r in R if r.kind in CHASSIS_KINDS)


def test_every_region_described():
    assert all(r.label and len(r.description) > 10 for r in R)
