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


def test_no_overlaps_except_the_port_inside_the_laptop():
    for i, a in enumerate(ANATOMY.regions):
        for b in ANATOMY.regions[i + 1:]:
            if {a.id, b.id} == {"laptop", "usbc-out"}:
                continue
            assert not (a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h), (a.id, b.id)


def test_the_usb_c_cable_is_four_fast_pairs_and_one_usb_2_pair():
    links = [r for r in ANATOMY.regions if r.kind == "link"]
    assert [r.id for r in links] == ["pair-1", "pair-2", "pair-3", "pair-4", "usb2-pair"]
    for r in links:
        near = {w.b for w in ANATOMY.wires if w.a == r.id} | {w.a for w in ANATOMY.wires if w.b == r.id}
        assert near == {"usbc-out", "usbc-in"}, r.id


def test_each_other_cable_runs_from_the_laptop_to_its_own_socket():
    for cable, socket in (("cable-dp", "dp-in"), ("cable-data", "data-in")):
        near = {w.b for w in ANATOMY.wires if w.a == cable} | {w.a for w in ANATOMY.wires if w.b == cable}
        assert near == {"laptop", socket}


def test_the_webcam_is_not_drawn_inside_the_monitor():
    monitor = [r for r in ANATOMY.regions if r.zone == "monitor"]
    bottom = max(r.y + r.h for r in monitor)
    assert BY_ID["webcam"].zone == "desk" and BY_ID["webcam"].y > bottom + 1.3


def test_wires_join_real_regions():
    assert all(w.a in BY_ID and w.b in BY_ID for w in ANATOMY.wires)


def test_no_photos_ship_and_sources_are_cited():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)
    assert ANATOMY.sources
