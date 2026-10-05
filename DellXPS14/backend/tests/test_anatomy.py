"""Geometry/data invariants for the XPS 14 board-and-SoC map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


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


def test_four_identical_p_cores():
    pcores = _of("pcore")
    assert {r.id for r in pcores} == {f"pcore-{i}" for i in range(1, 5)}
    first = pcores[0]
    for r in pcores[1:]:
        assert (r.w, r.h) == (first.w, first.h), r.id


def test_the_ring_spans_every_big_core():
    """The ring bus and L3 run beneath every P-core and E-core cluster:
    the big cores share it, so the drawing puts all of them on it."""
    (ring,) = _of("ring")
    for r in _of("pcore") + _of("ecore"):
        assert ring.x <= r.x and r.x + r.w <= ring.x + ring.w, r.id
        assert r.y + r.h <= ring.y, f"{r.id} is not above the ring"


def test_the_low_power_island_sits_apart_from_the_ring():
    """The twin's geometry lesson. The LP island is on the compute tile (it
    is the same die; the drawing does not pretend otherwise) but it is not
    on the ring: it sits below the ring with a visible gap, touching no big
    core, which is what lets the ring and the L3 power down while it runs."""
    (island,) = _of("lpcore")
    (ring,) = _of("ring")
    assert island.tile == ring.tile == "compute"
    assert island.y >= ring.y + ring.h + 3, "the island must be visibly apart from the ring"
    for r in _of("pcore") + _of("ecore"):
        assert r.tile == "compute"
        assert island.y >= r.y + r.h + 3, f"island touches {r.id}"


def test_the_island_sits_beside_the_memory_side_cache():
    """It reaches memory through the memory-side cache, not the ring: the
    two are drawn on the same row, side by side."""
    (island,) = _of("lpcore")
    (msc,) = _of("cache")
    assert island.y == msc.y and island.x + island.w <= msc.x


def test_the_package_is_three_separate_tiles():
    """Compute, graphics and platform tiles: their bounding boxes never
    overlap, and memory lives on the board, off the package."""
    boxes = {}
    for r in ANATOMY.regions:
        if r.tile == "board":
            continue
        x0, y0, x1, y1 = boxes.get(r.tile, (r.x, r.y, r.x + r.w, r.y + r.h))
        boxes[r.tile] = (min(x0, r.x), min(y0, r.y), max(x1, r.x + r.w), max(y1, r.y + r.h))
    assert set(boxes) == {"compute", "gpu", "platform"}
    tiles = list(boxes.items())
    for i, (na, a) in enumerate(tiles):
        for nb, b in tiles[i + 1:]:
            disjoint = a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]
            assert disjoint, f"tile {na} overlaps tile {nb}"
    assert BY_ID["lpddr5x"].tile == "board"
    assert BY_ID["npu"].tile == BY_ID["media"].tile == BY_ID["msc"].tile == "compute"


def test_the_battery_is_the_biggest_thing_drawn():
    """The pack is the fixed budget the day is spent against."""
    battery = BY_ID["battery"]
    for r in ANATOMY.regions:
        if r.id != "battery":
            assert r.w * r.h < battery.w * battery.h, r.id


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_battery_life_figures_are_labelled_as_dells_claim():
    for s in ANATOMY.stats:
        if "27 h" in s.value:
            assert "Dell" in s.label


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "tile" in data["regions"][0]
