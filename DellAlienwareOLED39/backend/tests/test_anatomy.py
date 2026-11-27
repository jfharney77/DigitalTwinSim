"""Geometry/data invariants for the AW3926QW monitor map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import HUD_ZONE, ZONES
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _panel_box():
    zones = _of("pixels")
    x0 = min(r.x for r in zones)
    y0 = min(r.y for r in zones)
    x1 = max(r.x + r.w for r in zones)
    y1 = max(r.y + r.h for r in zones)
    return x0, y0, x1, y1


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


def test_there_is_no_backlight():
    """The twin's geometry lesson, first half: nothing on the map is a
    backlight, and no kind exists to draw one with."""
    assert "backlight" not in EXPECTED_KINDS
    for r in ANATOMY.regions:
        assert "backlight" not in r.id and "backlight" not in r.kind
        assert "backlight" not in r.label.lower(), r.id


def test_the_pixel_zones_are_identical_and_match_the_engine():
    zones = _of("pixels")
    assert {r.id for r in zones} == set(ZONES)
    assert len(zones) == 12
    first = zones[0]
    for r in zones[1:]:
        assert (r.w, r.h) == (first.w, first.h), r.id


def test_the_pixel_zones_tile_the_panel_with_no_gaps():
    """Every part of the panel is emitter: the twelve zones cover their
    bounding box exactly (they do not overlap, so equal area means no gap)."""
    x0, y0, x1, y1 = _panel_box()
    area = sum(r.w * r.h for r in _of("pixels"))
    assert abs(area - (x1 - x0) * (y1 - y0)) < 1e-9
    rows = sorted({r.y for r in _of("pixels")})
    cols = sorted({r.x for r in _of("pixels")})
    assert (len(rows), len(cols)) == (3, 4)


def test_nothing_else_is_drawn_on_or_around_the_light():
    """Second half of the lesson: the only regions inside the panel's box
    are pixel zones, and everything else sits strictly below it. No frame of
    lamps beside the picture, no layer behind it."""
    x0, y0, x1, y1 = _panel_box()
    for r in ANATOMY.regions:
        if r.kind == "pixels":
            continue
        assert r.y >= y1, f"{r.id} is not below the panel"


def test_the_panel_is_most_of_the_drawing():
    """The pixels are the product: more area than everything else together."""
    pixels = sum(r.w * r.h for r in _of("pixels"))
    rest = sum(r.w * r.h for r in ANATOMY.regions if r.kind != "pixels")
    assert pixels > rest
    assert pixels > 0.5 * ANATOMY.width * ANATOMY.height


def test_the_drivers_run_the_full_width_directly_under_the_panel():
    """Every column of pixels needs a driver channel."""
    x0, _, x1, y1 = _panel_box()
    (drv,) = _of("drive")
    assert drv.x <= x0 and drv.x + drv.w >= x1
    assert 0 <= drv.y - y1 <= 2
    for r in ANATOMY.regions:
        if r.kind not in ("pixels", "drive"):
            assert r.y >= drv.y + drv.h, f"{r.id} sits above the drivers"


def test_the_hud_zone_is_a_bottom_corner():
    """A game puts its HUD in a corner; the static zone is bottom-left."""
    hud = BY_ID[HUD_ZONE]
    x0, _, _, y1 = _panel_box()
    assert hud.x == x0 and hud.y + hud.h == y1


def test_panel_care_sits_beside_the_timing_controller():
    """Care works through the timing controller: same row, adjacent."""
    (tcon,) = _of("tcon")
    (care,) = _of("care")
    assert tcon.y == care.y and tcon.h == care.h
    assert 0 < care.x - (tcon.x + tcon.w) <= 3


def test_exactly_one_of_each_electronics_kind():
    for kind in EXPECTED_KINDS - {"pixels"}:
        assert len(_of(kind)) == 1, kind


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_no_product_photos_ship():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_brightness_and_price_figures_say_where_they_come_from():
    for s in ANATOMY.stats:
        if "1,300" in s.value or "300 nits" in s.value or "$" in s.value:
            assert "reported" in s.value.lower(), s.label


def test_the_backlight_stat_says_none():
    (stat,) = [s for s in ANATOMY.stats if s.label == "Backlight"]
    assert stat.value == "None"


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "kind" in data["regions"][0]
