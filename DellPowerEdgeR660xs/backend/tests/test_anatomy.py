"""Geometry/data invariants for the PowerEdge R660xs block map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BOXES = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _x_within(inner, outer) -> bool:
    return outer.x <= inner.x and inner.x + inner.w <= outer.x + outer.w


def _x_overlap(a, b) -> bool:
    return a.x < b.x + b.w and b.x < a.x + a.w


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds():
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_positive_size():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x
                or b.x + b.w <= a.x
                or a.y + a.h <= b.y
                or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_two_sockets_each_with_its_dimms():
    assert [r.id for r in _of("cpu")] == ["cpu1", "cpu2"]
    assert [r.id for r in _of("dimm")] == ["dimms-cpu1", "dimms-cpu2"]
    assert [r.id for r in _of("riser")] == ["riser"]


def test_air_passes_the_fans_before_the_sockets():
    fans = BOXES["fans"]
    assert BOXES["drives"].y > fans.y
    for r in _of("cpu") + _of("dimm"):
        assert r.y + r.h <= fans.y, r.id


def test_the_engine_lights_only_regions_the_map_draws():
    from app.engine import simulate
    from app.rules import DEFAULT_BUILD

    ids = {r.id for r in ANATOMY.regions}
    for b in (DEFAULT_BUILD, DEFAULT_BUILD._replace(config="8x25-sas3-rear"), DEFAULT_BUILD._replace(tdp=225, config="4x35")):
        for s in simulate(b):
            assert set(s.active_regions) <= ids


def test_no_photographs_ship_with_this_twin():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_sources_are_dell_pages_and_the_unread_one_says_so():
    assert ANATOMY.stats and ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and ("dell.com" in s.url or "delltechnologies.com" in s.url), s.url
    assert len({s.url for s in ANATOMY.sources}) == len(ANATOMY.sources)
    thermal = [s for s in ANATOMY.sources if "thermal-restrictions" in s.url]
    assert len(thermal) == 1 and "summarised" in thermal[0].label


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
