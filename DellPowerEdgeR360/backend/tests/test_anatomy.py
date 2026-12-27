"""Geometry/data invariants for the PowerEdge R360 block map."""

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


def test_one_socket_one_of_everything():
    for kind in EXPECTED_KINDS:
        assert len(_of(kind)) == 1, kind


def test_the_heat_sink_sits_directly_on_the_processor():
    (cpu,), (sink,) = _of("cpu"), _of("heatsink")
    assert (sink.x, sink.w) == (cpu.x, cpu.w)
    assert sink.y + sink.h <= cpu.y


def test_all_air_passes_the_fans_before_anything_the_room_judges():
    """Front at the bottom: the drive cage, then the fans, then every part
    Dell's A3/A4 list can refuse."""
    (fans,), (drives,) = _of("cooling"), _of("storage")
    assert drives.y >= fans.y + fans.h
    for r in _of("cpu") + _of("heatsink") + _of("boot") + _of("gpu") + _of("riser"):
        assert r.y + r.h <= fans.y, r.id
        assert _x_within(r, fans), r.id
    assert (fans.x, fans.w) == (drives.x, drives.w)


def test_the_engine_lights_only_regions_the_map_draws():
    from app.engine import _PART_REGION

    ids = {r.id for r in ANATOMY.regions}
    assert set(_PART_REGION.values()) <= ids


def test_no_photographs_ship_with_this_twin():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_sources_are_dell_pages_and_the_unread_one_says_so():
    assert ANATOMY.stats and ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and ("dell.com" in s.url or "delltechnologies.com" in s.url), s.url
    assert len({s.url for s in ANATOMY.sources}) == len(ANATOMY.sources)
    guide = [s for s in ANATOMY.sources if "technical-guide" in s.url]
    assert len(guide) == 1 and "403" in guide[0].label


def test_the_illustrative_closet_is_labelled_as_one():
    closet = next(s for s in ANATOMY.stats if s.label == "The twin's closet")
    assert closet.value.startswith("Illustrative")


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
