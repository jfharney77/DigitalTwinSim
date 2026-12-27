"""Geometry/data invariants for the T560 map. The drawing carries the twin's
idea: a tower's surroundings are part of its design, and those surroundings
are a room and one wall socket."""

from typing import get_args

from app.anatomy import ANATOMY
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


def test_counts_match_the_product():
    """Two processors, sixteen slots in four banks, eight fans, two supplies
    (Dell's technical guide)."""
    assert len(_by_kind("cpu")) == 2
    assert len(_by_kind("memory")) == 4
    assert len(_by_kind("cooling")) == 8
    assert len(_by_kind("power")) == 2
    for kind in ("storage", "raid", "management", "network", "expansion", "boot"):
        assert len(_by_kind(kind)) == 1, kind


def test_twins_are_drawn_alike():
    for kind in ("cpu", "cooling", "power"):
        sizes = {(r.w, r.h) for r in _by_kind(kind)}
        assert len(sizes) == 1, kind


def test_the_only_things_outside_the_chassis_are_the_room_and_one_socket():
    """The lesson in the drawing. A rack server's surroundings are a hall
    full of infrastructure; this server's are room air and a wall socket.
    Nothing else is drawn outside the sheet metal, and there is exactly one
    socket."""
    x0, _, x1, _ = _chassis_box()
    outside = [
        r for r in ANATOMY.regions if r.x + r.w <= x0 or r.x >= x1
    ]
    assert {r.kind for r in outside} == {"room", "outlet"}
    assert {r.id for r in outside} == {
        r.id for r in ANATOMY.regions if r.kind not in CHASSIS_KINDS
    }
    assert len(_by_kind("outlet")) == 1
    assert len(_by_kind("room")) == 2


def test_the_wall_socket_is_the_smallest_thing_drawn():
    """The binding constraint is small and unremarkable, and is drawn so."""
    outlet = _one("wall-outlet")
    for r in ANATOMY.regions:
        if r.id != outlet.id:
            assert outlet.w * outlet.h < r.w * r.h, r.id


def test_air_comes_from_the_room_and_returns_to_it():
    """Intake at the front, exhaust at the rear, both the same kind of
    region and both touching the map's edge: there is no duct, plenum or
    aisle between the server and the room."""
    x0, _, x1, _ = _chassis_box()
    intake, exhaust = _one("room-intake"), _one("room-exhaust")
    assert intake.kind == exhaust.kind == "room"
    assert intake.x == 0 and intake.x + intake.w <= x0
    assert exhaust.x >= x1 and exhaust.x + exhaust.w == ANATOMY.width
    # Nothing sits between the room and the chassis on either side.
    for r in ANATOMY.regions:
        if r.kind in CHASSIS_KINDS:
            assert intake.x + intake.w <= r.x and r.x + r.w <= exhaust.x, r.id


def test_all_the_air_passes_through_the_fan_wall():
    """Front to rear: drives, then the fan wall, then the board. The fans
    are a column that spans the height of everything behind them, so no
    path from the front to the processors avoids them."""
    fans = _by_kind("cooling")
    bay = _one("drive-bay")
    board = _by_kind("cpu") + _by_kind("memory")
    assert len({f.x for f in fans}) == 1, "the fans are not one wall"
    fan_x0, fan_x1 = fans[0].x, fans[0].x + fans[0].w
    assert bay.x + bay.w <= fan_x0
    assert all(fan_x1 <= r.x for r in board)
    top = min(f.y for f in fans)
    bottom = max(f.y + f.h for f in fans)
    board_top = min(r.y for r in board)
    board_bottom = max(r.y + r.h for r in board)
    assert top <= board_top + 1 and bottom >= board_bottom - 1
    # The gaps between fans are small: it is a wall, not a row of holes.
    ys = sorted(f.y for f in fans)
    for a, b in zip(ys, ys[1:]):
        assert b - a - fans[0].h <= 1.0


def test_the_supplies_sit_at_the_rear_beside_the_socket():
    """Power enters at the top rear: the socket is behind the chassis and
    level with the supplies, which are the rear-most, top-most parts."""
    outlet = _one("wall-outlet")
    _, y0, x1, _ = _chassis_box()
    for psu in _by_kind("power"):
        assert psu.x + psu.w == x1
        assert psu.x + psu.w <= outlet.x
    top_psu = min(_by_kind("power"), key=lambda r: r.y)
    assert top_psu.y == y0
    assert top_psu.y <= outlet.y < max(p.y + p.h for p in _by_kind("power"))


def test_the_map_is_a_side_view_wider_than_tall():
    """The chassis is 660.6 mm deep and 446 mm tall; the drawing keeps
    roughly that proportion."""
    x0, y0, x1, y1 = _chassis_box()
    ratio = (x1 - x0) / (y1 - y0)
    assert 1.3 <= ratio <= 1.9, ratio


def test_sources_and_stats_present():
    assert len(ANATOMY.sources) >= 3
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)
    assert any("technical-guide" in s.url for s in ANATOMY.sources)
    assert len(ANATOMY.stats) >= 8


def test_photos_are_local_and_credited():
    """No product photos ship; the one illustration is local and says whose
    it is."""
    photos = [ANATOMY.photo, *[r.photo for r in ANATOMY.regions]]
    for p in photos:
        if p is not None:
            assert p.url.startswith("/") and "//" not in p.url
            assert "not a Dell product image" in p.credit


def test_dells_own_placement_is_stated():
    """Research changed the brief: Dell's guide calls the T560 appropriate
    for an attended data center. The overview has to say so."""
    assert "attended data center" in ANATOMY.overview


def test_flow_paths_are_the_two_cords_and_each_reads_its_own_supply():
    """future_enhancements/11: the moving markers follow data. Each cord's
    rate is its own supply's trace field, which exists, is a number, never
    goes negative and is above zero somewhere. With cord A pulled its field
    is zero while cord B's is not, so the picture shows one cord stopped. The
    cords cross the gap between the supplies and the socket and no block
    stands in it, so no marker sits on a label."""
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    paths = {p.id: p for p in ANATOMY.flow_paths}
    assert set(paths) == {"cord-a", "cord-b"}
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    assert paths["cord-a"].rate_field == "supply_a_watts"
    assert paths["cord-b"].rate_field == "supply_b_watts"
    pulled = next(s for s in trace if s.phase == "cordpull")
    assert pulled.supply_a_watts == 0 < pulled.supply_b_watts
    assert "psu-1" not in pulled.active_regions and "psu-2" in pulled.active_regions
    for path in ANATOMY.flow_paths:
        (x1, y1), (x2, y2) = path.points
        left, right = min(x1, x2), max(x1, x2)
        low, high = min(y1, y2), max(y1, y2)
        for r in ANATOMY.regions:
            overlaps = r.x < right and r.x + r.w > left and r.y < high and r.y + r.h > low
            assert not overlaps, (path.id, r.id)
