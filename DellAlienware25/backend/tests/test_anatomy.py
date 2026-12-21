"""Geometry of the map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

BY_ID = {r.id: r for r in ANATOMY.regions}


def test_ids_unique_and_in_bounds():
    assert len(BY_ID) == len(ANATOMY.regions)
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id
        assert r.w > 0 and r.h > 0


def test_every_kind_is_drawn():
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_no_overlaps_except_the_output_inside_the_pc():
    for i, a in enumerate(ANATOMY.regions):
        for b in ANATOMY.regions[i + 1:]:
            if {a.id, b.id} == {"pc", "gpu-out"}:
                continue
            assert not (a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h), (a.id, b.id)


def test_only_a_cable_stands_between_the_pc_and_a_socket():
    for cable in ("cable-dp", "cable-hdmi"):
        near = {w.b for w in ANATOMY.wires if w.a == cable} | {w.a for w in ANATOMY.wires if w.b == cable}
        assert "pc" in near and any(BY_ID[n].kind == "videoin" for n in near)


def test_wires_join_real_regions():
    assert all(w.a in BY_ID and w.b in BY_ID for w in ANATOMY.wires)


def test_no_photos_ship_and_sources_are_cited():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)
    assert ANATOMY.sources


def test_the_rule_sources_are_the_shared_modules():
    from app import anatomy
    from twinkit import displaytiming as dt

    for name in ("LINUX_CVT_URL", "CVT_WIKI_URL", "HDMI_WIKI_URL", "VESA_DP14_URL"):
        assert getattr(anatomy, name) == getattr(dt, name)
    assert {s.url for s in ANATOMY.sources} >= {anatomy.LINUX_CVT_URL, anatomy.HDMI_WIKI_URL}
