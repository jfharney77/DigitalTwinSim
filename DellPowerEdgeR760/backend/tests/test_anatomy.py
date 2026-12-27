"""Geometry/data invariants for the R760 chassis floorplan."""

from app.anatomy import ANATOMY
from app.models import RegionKind
from typing import get_args

EXPECTED_KINDS = set(get_args(RegionKind))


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


def test_six_cooling_fans():
    fans = [r for r in ANATOMY.regions if r.kind == "cooling"]
    assert len(fans) == 6


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds <= EXPECTED_KINDS
    # The floorplan should exercise every kind the model defines.
    assert kinds == EXPECTED_KINDS


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_photo_credit_present():
    assert ANATOMY.photo is not None
    assert ANATOMY.photo.credit.strip()
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.credit.strip(), r.id


def test_camel_case_wire_format():
    # Spot-check the alias generator end to end.
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]


def test_every_block_is_readable_at_level_one():
    """The power-on page tells the reader to click a block, so the text that
    comes back has to be written for whoever is reading the rest of the page.
    Every region description is authored at level 1, not just the overview."""
    from app.leveling import leveled

    novice = leveled(ANATOMY, 1)
    for region, plain in zip(novice.regions, ANATOMY.regions):
        assert region.description != plain.description, (
            f"{region.id} reads the same at level 1 as at level 3 — a newcomer "
            f"who clicks it gets the technical register"
        )


# --- Photo hotspots (PhotoKey: the photo as a key to the drawing) -------------


def _photos_with_hotspots(anatomy):
    photos = [anatomy.photo] + [r.photo for r in anatomy.regions]
    return [p for p in photos if p is not None and p.hotspots]


def _check_hotspots(anatomy):
    ids = {r.id for r in anatomy.regions}
    assert anatomy.photo is not None and anatomy.photo.hotspots, (
        "the anatomy photo is the one PhotoKey shows; it must carry hotspots")
    for photo in _photos_with_hotspots(anatomy):
        seen = set()
        for h in photo.hotspots:
            assert h.region_id in ids, f"{photo.url}: no region {h.region_id!r}"
            assert h.region_id not in seen, (
                f"{photo.url}: {h.region_id!r} has two hotspots")
            seen.add(h.region_id)
            assert len(h.points) >= 3, f"{h.region_id}: a polygon needs three points"
            for x, y in h.points:
                assert 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0, (
                    f"{h.region_id}: ({x}, {y}) is outside the photo")


def test_photo_hotspots_resolve_and_stay_inside_the_photo():
    _check_hotspots(ANATOMY)


def test_hotspots_are_camel_case_on_the_wire():
    wire = ANATOMY.model_dump(by_alias=True)["photo"]["hotspots"][0]
    assert set(wire) == {"regionId", "points"}


def test_every_region_has_depth_for_the_isometric_view():
    """future_enhancements/15: this twin is an isometric pilot, so every
    region carries a z and a height; parts whose footprints overlap must sit
    at different levels; and there is more than one level, or exploding the
    view would move nothing."""
    regions = ANATOMY.regions
    for r in regions:
        assert r.z is not None and r.z >= 0, r.id
        assert r.height is not None and r.height > 0, r.id
    assert len({r.z for r in regions}) >= 2
    for a in regions:
        for b in regions:
            if a.id < b.id and a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h:
                assert a.z + a.height <= b.z or b.z + b.height <= a.z, (a.id, b.id)
