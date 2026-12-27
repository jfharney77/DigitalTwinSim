"""Geometry of the map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind
from app.profiles import FACTS

BY_ID = {r.id: r for r in ANATOMY.regions}


def test_ids_unique_and_in_bounds():
    assert len(BY_ID) == len(ANATOMY.regions)
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id
        assert r.w > 0 and r.h > 0


def test_every_kind_is_drawn():
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_no_overlaps():
    for i, a in enumerate(ANATOMY.regions):
        for b in ANATOMY.regions[i + 1:]:
            assert not (a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h), (a.id, b.id)


def test_the_panel_is_the_five_layers_dell_names_in_dells_order():
    stack = sorted((r for r in ANATOMY.regions if r.kind in ("panel", "heatsink")), key=lambda r: r.y)
    assert [r.id for r in stack] == ["film", "qd-layer", "blue-layer", "backplane", "graphite"]
    dell = FACTS["q_stack"].value
    assert len(dell) == 5
    for region, name in zip(stack, dell):
        first = name.split()[0].lower()
        assert first in region.label.lower(), (region.id, name)


def test_each_cable_runs_from_the_graphics_card_to_its_own_socket():
    for cable, socket in (("cable-dp", "dp-in"), ("cable-hdmi", "hdmi-in")):
        near = {w.b for w in ANATOMY.wires if w.a == cable} | {w.a for w in ANATOMY.wires if w.b == cable}
        assert near == {"gpu", socket}


def test_the_two_strips_are_the_same_size_and_sit_under_the_monitor():
    q, d = BY_ID["strip-q"], BY_ID["strip-d"]
    assert (q.x, q.w, q.h) == (d.x, d.w, d.h) and q.zone == d.zone == "compare"
    monitor = [r for r in ANATOMY.regions if r.zone == "monitor"]
    assert q.y > max(r.y + r.h for r in monitor) + 1.3 and d.y > q.y + q.h


def test_wires_join_real_regions():
    assert all(w.a in BY_ID and w.b in BY_ID for w in ANATOMY.wires)


def test_no_photos_ship_and_sources_are_cited():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)
    assert len(ANATOMY.sources) == 5
    assert any("retailer's copy" in s.label for s in ANATOMY.sources)
