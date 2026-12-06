"""Geometry/data invariants for the T160 map. The drawing carries the twin's
idea: one of nearly everything, and the options that would add a spare are
drawn and left dark."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import simulate
from app.models import CHASSIS_KINDS, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))


def _by_kind(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(rid):
    return next(r for r in ANATOMY.regions if r.id == rid)


def _chassis_box():
    parts = [r for r in ANATOMY.regions if r.kind in CHASSIS_KINDS]
    return (
        min(r.x for r in parts),
        min(r.y for r in parts),
        max(r.x + r.w for r in parts),
        max(r.y + r.h for r in parts),
    )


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
        assert r.label.strip() and len(r.description) > 80, r.id


def test_every_kind_is_exercised():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_there_is_one_supply_and_one_processor_and_no_second_to_light():
    """The lesson in the drawing, from Dell's guide: one AC cabled power
    supply unit, one processor. A second region of either kind would be a
    part the product does not have."""
    assert [r.id for r in _by_kind("power")] == ["psu"]
    assert [r.id for r in _by_kind("cpu")] == ["cpu"]
    assert len(_by_kind("outlet")) == 1
    assert len(_by_kind("room")) == 2


def test_counts_match_dells_documents():
    """Four memory sockets, three 3.5-inch bays and one 2.5-inch cage, one
    standard fan and one optional PCIe fan, two PCIe slots, one BOSS."""
    assert len(_by_kind("memory")) == 4
    assert [r.id for r in _by_kind("storage")] == ["drive-1", "drive-2", "drive-3", "cage-25"]
    assert {r.id for r in _by_kind("cooling")} == {"fan-std", "fan-pcie"}
    assert len(_by_kind("expansion")) == 2
    for kind in ("raid", "management", "network", "boot"):
        assert len(_by_kind(kind)) == 1, kind


def test_every_unbought_option_is_drawn_and_never_lit():
    """The options that would add a spare, or more of something, are on the
    map so the reader can see what was not bought. The trace never lights
    them, and each says so."""
    lit = {rid for s in simulate() for rid in s.active_regions}
    dark = {r.id for r in ANATOMY.regions} - lit
    assert dark == {
        "drive-3", "cage-25", "fan-pcie", "boss", "dimm-3", "dimm-4", "pcie-1", "pcie-2",
    }
    for rid in ("drive-3", "cage-25", "fan-pcie", "boss", "pcie-1", "pcie-2"):
        text = _one(rid).description.lower()
        assert "traced build" in text, rid


def test_like_parts_are_drawn_alike():
    for ids in (["drive-1", "drive-2", "drive-3"], ["dimm-1", "dimm-2", "dimm-3", "dimm-4"], ["pcie-1", "pcie-2"]):
        assert len({(_one(i).w, _one(i).h) for i in ids}) == 1, ids


def test_the_only_things_outside_the_chassis_are_the_room_and_one_socket():
    x0, _, x1, _ = _chassis_box()
    outside = [r for r in ANATOMY.regions if r.x + r.w <= x0 or r.x >= x1]
    assert {r.kind for r in outside} == {"room", "outlet"}
    assert {r.id for r in outside} == {
        r.id for r in ANATOMY.regions if r.kind not in CHASSIS_KINDS
    }


def test_the_wall_socket_is_the_smallest_thing_drawn():
    """The socket is never the problem, and is drawn small. It is also the
    only thing lit when the supply fails."""
    outlet = _one("wall-outlet")
    for r in ANATOMY.regions:
        if r.id != outlet.id:
            assert outlet.w * outlet.h < r.w * r.h, r.id


def test_air_comes_from_the_room_and_returns_to_it():
    x0, _, x1, _ = _chassis_box()
    intake, exhaust = _one("room-intake"), _one("room-exhaust")
    assert intake.kind == exhaust.kind == "room"
    assert intake.x == 0 and intake.x + intake.w <= x0
    assert exhaust.x >= x1 and exhaust.x + exhaust.w == ANATOMY.width
    for r in ANATOMY.regions:
        if r.kind in CHASSIS_KINDS:
            assert intake.x + intake.w <= r.x and r.x + r.w <= exhaust.x, r.id


def test_the_supply_sits_at_the_top_rear_level_with_the_socket():
    outlet, psu = _one("wall-outlet"), _one("psu")
    _, y0, x1, _ = _chassis_box()
    assert psu.x + psu.w == x1 and psu.y == y0
    assert psu.x + psu.w <= outlet.x
    assert psu.y <= outlet.y < psu.y + psu.h


def test_the_drives_are_at_the_front():
    x0, _, _, _ = _chassis_box()
    for r in _by_kind("storage"):
        assert r.x == x0, r.id
    assert all(r.x > _one("drive-1").x + _one("drive-1").w for r in _by_kind("cpu") + _by_kind("power"))


def test_the_map_is_a_side_view_of_a_shallow_box():
    """The chassis is 403.8 mm deep and 329.5 mm tall, a ratio of 1.23; the
    drawing keeps roughly that, and is squarer than the T560's."""
    x0, y0, x1, y1 = _chassis_box()
    ratio = (x1 - x0) / (y1 - y0)
    assert 1.1 <= ratio <= 1.45, ratio


def test_sources_and_stats_present():
    assert len(ANATOMY.sources) >= 10
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)
    assert any("technical-guide" in s.url for s in ANATOMY.sources)
    assert sum("t160_ism_pub" in s.url for s in ANATOMY.sources) >= 8
    assert len(ANATOMY.stats) >= 10


def test_every_source_says_how_it_was_read():
    """A label names the document and how this project read it: through a
    mirror, through a summary, or not at all."""
    for s in ANATOMY.sources:
        assert any(w in s.label for w in ("mirrored copy", "summarised", "returned 403")), s.label


def test_photos_are_local_and_credited():
    """No product photos ship; the one illustration is local and says whose
    it is."""
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    photos = [ANATOMY.photo, *[r.photo for r in ANATOMY.regions]]
    assert [p for p in photos if p is not None] == [ANATOMY.photo]
    for p in photos:
        if p is not None:
            assert p.url.startswith("/") and "//" not in p.url
            assert "not a Dell product image" in p.credit
            assert (public / p.url.lstrip("/")).exists()


def test_the_overview_states_dells_own_words():
    """One cabled supply, and Dell's own placement of the product."""
    assert "one AC cabled power supply unit" in ANATOMY.overview
    assert "quiet office" in ANATOMY.overview
    assert "no redundant option" in ANATOMY.overview


def test_the_documents_disagreement_about_memory_speed_is_reported():
    text = _one("dimm-1").description
    assert "4,400 MT/s" in text and "6,400 MT/s" in text and "disagree" in text


def test_the_flow_path_is_the_one_cord_and_it_stops_when_the_supply_fails():
    """future_enhancements/11: the moving markers follow data. The cord's
    rate is wall watts, which is zero on the supply-failure step while the
    socket is still lit. The cord crosses the gap between the supply and the
    socket, where no block stands."""
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert [p.id for p in ANATOMY.flow_paths] == ["cord"]
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    path = ANATOMY.flow_paths[0]
    assert path.rate_field == "wall_watts"
    failed = next(s for s in trace if s.phase == "psufail")
    assert failed.wall_watts == 0 and "wall-outlet" in failed.active_regions
    (x1, y1), (x2, y2) = path.points
    left, right = min(x1, x2), max(x1, x2)
    low, high = min(y1, y2), max(y1, y2)
    for r in ANATOMY.regions:
        overlaps = r.x < right and r.x + r.w > left and r.y < high and r.y + r.h > low
        assert not overlaps, (path.id, r.id)
