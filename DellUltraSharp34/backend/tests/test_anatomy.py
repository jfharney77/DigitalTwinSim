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


def test_no_overlaps():
    for i, a in enumerate(ANATOMY.regions):
        for b in ANATOMY.regions[i + 1:]:
            assert not (a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h), (a.id, b.id)


def test_only_one_cable_touches_the_laptop():
    touching = [w for w in ANATOMY.wires if "laptop" in (w.a, w.b)]
    assert len(touching) == 1
    other = touching[0].b if touching[0].a == "laptop" else touching[0].a
    assert other == "cable-1" and BY_ID[other].kind == "thunderbolt"


def test_the_second_monitor_is_reached_only_through_the_first():
    def neighbours(rid):
        return {w.b for w in ANATOMY.wires if w.a == rid} | {w.a for w in ANATOMY.wires if w.b == rid}

    assert neighbours("cable-2") == {"tb-out-a", "tb-in-b"}
    assert BY_ID["tb-out-a"].zone == "monitor-a" and BY_ID["tb-in-b"].zone == "monitor-b"
    # Every wire runs left to right between different columns, which is how
    # the map draws them.
    for w in ANATOMY.wires:
        a, b = BY_ID[w.a], BY_ID[w.b]
        left, right = (a, b) if a.x <= b.x else (b, a)
        assert left.x + left.w <= right.x, (w.a, w.b)


def test_wires_join_real_regions():
    assert all(w.a in BY_ID and w.b in BY_ID for w in ANATOMY.wires)


def test_no_photos_ship_and_sources_are_cited():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)
    assert ANATOMY.sources


def test_the_rule_sources_are_cited():
    from app import anatomy, chain

    assert {s.url for s in ANATOMY.sources} >= {anatomy.TB_WIKI_URL, anatomy.DP_WIKI_URL, chain.TUNNEL_URL}
