"""Geometry invariants for the Pro Rugged 12 Tablet heat map."""

from typing import get_args

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.main import app as api
from app.models import RegionKind

BY_ID = {r.id: r for r in ANATOMY.regions}
INSIDE_KINDS = ("display", "cpu", "fan", "battery", "platform")


def _of(*kinds):
    return [r for r in ANATOMY.regions if r.kind in kinds]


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


def test_every_region_described_and_every_kind_used():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_the_shell_closes_a_box_around_every_heat_source():
    """The twin's geometry lesson: face above, back below, sealed edges on
    both sides, and every part that makes heat inside all four."""
    face, back = BY_ID["face"], BY_ID["back"]
    left, right = BY_ID["edge-left"], BY_ID["edge-right"]
    for r in _of(*INSIDE_KINDS):
        assert face.y + face.h <= r.y and r.y + r.h <= back.y, r.id
        assert left.x + left.w <= r.x and r.x + r.w <= right.x, r.id


def test_nothing_inside_touches_the_outside():
    """Sun and air lie outside the shell's span; no heat source shares an
    edge with either."""
    sun, air = BY_ID["sun"], BY_ID["air"]
    face, back = BY_ID["face"], BY_ID["back"]
    assert sun.y + sun.h <= face.y and back.y + back.h <= air.y
    for r in _of(*INSIDE_KINDS):
        assert r.y > sun.y + sun.h and r.y + r.h < air.y


def test_sources_cite_dell_and_intel():
    urls = " ".join(s.url for s in ANATOMY.sources)
    assert "dell.com" in urls and "intel.com" in urls


def test_endpoint_serves_the_anatomy():
    body = TestClient(api).get("/api/anatomy").json()
    assert body["id"] == "pro-rugged-12-tablet"
    assert len(body["regions"]) == len(ANATOMY.regions)
