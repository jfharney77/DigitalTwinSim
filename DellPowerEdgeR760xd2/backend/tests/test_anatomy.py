"""Geometry/data invariants for the PowerEdge R760xd2 block map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

BOXES = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds_and_positive():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            assert (a.x + a.w <= b.x or b.x + b.w <= a.x
                    or a.y + a.h <= b.y or b.y + b.h <= a.y), f"{a.id} overlaps {b.id}"


def test_every_region_described_and_kinds_are_the_declared_set():
    assert all(r.description.strip() for r in ANATOMY.regions)
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_both_drive_rows_stand_wholly_in_front_of_the_processors():
    """The one idea as geometry. Front is the left edge: the front row, then
    the middle row, then the fans, then both processors and their memory,
    then the rear module."""
    front, mid, rear = BOXES["drives-front"], BOXES["drives-mid"], BOXES["drives-rear"]
    fans = BOXES["fans"]
    assert front.x + front.w <= mid.x, "the middle row is behind the front row"
    assert mid.x + mid.w <= fans.x, "the fans are behind the middle row"
    for r in _of("cpu") + _of("dimm"):
        assert fans.x + fans.w <= r.x, f"{r.id} is not behind the fans"
        assert r.x + r.w <= rear.x, f"the rear module is not behind {r.id}"
    assert front.h == mid.h == fans.h == ANATOMY.height - 2, "every row spans the box: no way round"


def test_two_sockets_and_three_drive_regions():
    assert len(_of("cpu")) == len(_of("dimm")) == 2
    assert {r.id for r in _of("storage")} == {"drives-front", "drives-mid", "drives-rear"}


def test_no_photographs_ship_with_this_twin():
    assert ANATOMY.photo is None and all(r.photo is None for r in ANATOMY.regions)


def test_sources_are_dells_pages_plus_one_drive_datasheet():
    urls = [s.url for s in ANATOMY.sources]
    assert len(set(urls)) == len(urls)
    assert all(u.startswith("https://") for u in urls)
    others = [u for u in urls if "dell.com" not in u]
    assert others == [u for u in urls if "oracle.com" in u] and len(others) == 1


def test_estimates_are_labelled_in_the_stats():
    labels = {s.label: s.value for s in ANATOMY.stats}
    assert "twin's" in labels["Estimates"]


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data and "description" in data["regions"][0]
