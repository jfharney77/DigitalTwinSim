"""Geometry/data invariants for the N2248PX-ON closet map."""

import pathlib
from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds_and_sized():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x or b.x + b.w <= a.x
                or a.y + a.h <= b.y or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described_and_kinds_expected():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_power_flows_down_the_page():
    """The circuit and supplies sit above the PoE system, which sits above
    the ports, which sit above the devices they feed."""
    by = {r.id: r for r in ANATOMY.regions}
    for top, below in (
        ("outlet", "poe-system"), ("supply-1", "poe-system"), ("supply-2", "poe-system"),
        ("poe-system", "ports-type2"), ("poe-system", "ports-type3"),
        ("ports-type2", "cameras"), ("ports-type3", "access-points"),
    ):
        assert by[top].y + by[top].h <= by[below].y, (top, below)


def test_two_supply_bays_and_two_port_halves_are_equal_and_side_by_side():
    s1, s2 = sorted(_of("supply"), key=lambda r: r.x)
    assert (s1.w, s1.h, s1.y) == (s2.w, s2.h, s2.y) and [s1.id, s2.id] == ["supply-1", "supply-2"]
    t2, t3 = sorted(_of("ports"), key=lambda r: r.x)
    assert (t2.w, t2.h, t2.y) == (t3.w, t3.h, t3.y) and [t2.id, t3.id] == ["ports-type2", "ports-type3"]
    assert "30 W" in t2.label and "60 W" in t3.label


def test_each_device_group_sits_under_its_half_of_the_faceplate():
    by = {r.id: r for r in ANATOMY.regions}
    for ports, devices in (("ports-type2", "cameras"), ("ports-type3", "access-points")):
        assert (by[ports].x, by[ports].w) == (by[devices].x, by[devices].w)


def test_the_disagreements_are_open_questions_and_none_is_resolved():
    titles = " ".join(q.title for q in ANATOMY.open_questions)
    details = " ".join(q.detail for q in ANATOMY.open_questions)
    assert "one fewer than the round sum" in titles and "sharing factor" in titles
    for figure in ("19x30W or 9x60W", "32x30W and 7x60W", "1,479 W", "1,384 W", "1,567 W", "2x1050W"):
        assert figure in details, figure
    assert "more than 39 W and at most 54 W" in details
    assert "0.95" in details and "0.9 " in details
    assert "to confirm" in titles.lower() and "HTTP 403" in details


def test_every_source_says_whether_it_was_read():
    for src in ANATOMY.sources:
        assert (
            "read 2026-12-18" in src.label
            or "refused 403 on 2026-12-18" in src.label
            or "redirected to the store home page on 2026-12-18" in src.label
        ), src.label
    assert sum("(read 2026-12-18)" in s.label for s in ANATOMY.sources) == 3


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None and ANATOMY.photo.credit.strip()
    assert (PUBLIC / ANATOMY.photo.url.lstrip("/")).is_file()


def test_quoted_figures_say_so():
    for stat in ANATOMY.stats:
        if "1,274 W" in stat.value or "CAD" in stat.value:
            assert "not re-read" in stat.value, stat.label
    supply = next(r for r in ANATOMY.regions if r.id == "supply-1")
    assert "not re-read" in supply.description
    shelf = next(r for r in ANATOMY.regions if r.id == "shelf-connector")
    assert "not re-read" in shelf.description


def test_device_watts_are_called_estimates_wherever_they_appear():
    for rid in ("cameras", "access-points"):
        r = next(r for r in ANATOMY.regions if r.id == rid)
        assert "estimates" in r.description
