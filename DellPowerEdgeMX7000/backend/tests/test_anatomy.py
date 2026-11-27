"""Geometry invariants for the MX7000 map. The drawing carries three
lessons and each is pinned here: the profile sits with the slot and outside
the sled; nothing stands between a sled's cards and the Ethernet fabrics;
and the main distribution board stands in Fabric C's path alone."""

from __future__ import annotations

import pathlib

from app.anatomy import ANATOMY, LANE_H, LANE_Y, SLOTS, STRIP_H, STRIP_Y
from app.models import SLOT_KINDS

EXPECTED_KINDS = {
    "profile", "compute", "mezzanine", "fabric", "distribution",
    "storagefabric", "external", "management", "pool", "cooling", "power",
}
PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
BY_ID = {r.id: r for r in ANATOMY.regions}


def _slot(r):
    base, _, suffix = r.id.rpartition("-")
    return int(suffix[1:]) if base and suffix[:1] == "s" and suffix[1:].isdigit() else None


def _of(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _overlap(a, b) -> bool:
    return (
        a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h
    )


def _lanes_crossed(r) -> set[int]:
    return {
        s for s in SLOTS if r.y < LANE_Y[s] + LANE_H and LANE_Y[s] < r.y + r.h
    }


def _between(left, right) -> list:
    """Regions lying in the horizontal gap between two regions and sharing
    some height with both."""
    lo, hi = left.x + left.w, right.x
    out = []
    for r in ANATOMY.regions:
        if r.id in (left.id, right.id):
            continue
        in_gap = r.x < hi and lo < r.x + r.w
        shares = (
            r.y < left.y + left.h and left.y < r.y + r.h
            and r.y < right.y + right.h and right.y < r.y + r.h
        )
        if in_gap and shares:
            out.append(r)
    return out


def test_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_in_bounds_and_have_area():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_no_two_regions_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            assert not _overlap(a, b), (a.id, b.id)


def test_every_region_is_described():
    for r in ANATOMY.regions:
        assert r.label and len(r.description) > 80, r.id


def test_kinds_are_expected_set():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_counts_match_the_chassis():
    """Dell: two management modules, two I/O module slots in each of Fabrics
    A, B and C. One profile, one sled and one set of cards per drawn slot."""
    assert len(_of("management")) == 2
    assert len(_of("fabric")) == 4
    assert len(_of("storagefabric")) == 2
    assert len(_of("distribution")) == 1
    assert len(_of("pool")) == 1
    for kind in SLOT_KINDS:
        assert sorted(_slot(r) for r in _of(kind)) == SLOTS, kind


def test_the_four_lanes_are_identical_and_do_not_touch():
    def shape(slot):
        return sorted(
            (r.id.rpartition("-")[0], r.kind, r.x, r.w, r.h, r.y - LANE_Y[slot])
            for r in ANATOMY.regions if _slot(r) == slot
        )

    assert all(shape(s) == shape(1) for s in SLOTS)
    for a, b in zip(SLOTS, SLOTS[1:]):
        assert LANE_Y[a] + LANE_H < LANE_Y[b]


def test_slot_things_sit_inside_exactly_one_lane():
    for r in ANATOMY.regions:
        if r.kind not in SLOT_KINDS:
            assert _slot(r) is None, r.id
            continue
        slot = _slot(r)
        assert LANE_Y[slot] <= r.y and r.y + r.h <= LANE_Y[slot] + LANE_H, r.id
        assert _lanes_crossed(r) == {slot}, r.id


def test_the_profile_sits_with_the_slot_and_outside_the_sled():
    """Lesson one. The profile is in the slot's lane, so it is the slot's;
    it does not overlap the sled or its cards, so the sled can be removed
    from the drawing and the profile remain; and it is on the far side of
    the sled from the fabrics, so nothing about it is on the data path."""
    for s in SLOTS:
        profile, sled, mezz = (BY_ID[f"{k}-s{s}"] for k in ("profile", "sled", "mezz"))
        assert _lanes_crossed(profile) == {s}
        assert not _overlap(profile, sled) and not _overlap(profile, mezz)
        assert profile.x + profile.w < sled.x
        assert sled.x + sled.w <= mezz.x


def test_the_identity_pool_sits_with_management_above_the_lanes():
    pool = BY_ID["identity-pool"]
    for r in [pool, *_of("management")]:
        assert r.y + r.h < min(LANE_Y.values()), r.id
        assert not _lanes_crossed(r), r.id


def test_nothing_stands_between_the_cards_and_the_ethernet_fabrics():
    """Lesson two: no midplane for Fabrics A and B. Between any sled's
    mezzanine cards and any Fabric A or B module the only shapes drawn are
    other Fabric A or B modules."""
    for s in SLOTS:
        mezz = BY_ID[f"mezz-s{s}"]
        for iom in _of("fabric"):
            assert mezz.x + mezz.w <= iom.x
            blockers = [r for r in _between(mezz, iom) if r.kind != "fabric"]
            assert not blockers, (mezz.id, iom.id, [r.id for r in blockers])
        first = min(_of("fabric"), key=lambda r: r.x)
        assert _between(mezz, first) == []


def test_the_main_distribution_board_stands_in_fabric_c_path_only():
    """The honest exception: Fabric C is connected on the main distribution
    board. It lies between every sled's cards and every Fabric C module,
    and right of every Ethernet module."""
    board = BY_ID["main-db"]
    for iom in _of("fabric"):
        assert iom.x + iom.w <= board.x
    for s in SLOTS:
        mezz = BY_ID[f"mezz-s{s}"]
        for iom in _of("storagefabric"):
            assert board in _between(mezz, iom), (mezz.id, iom.id)


def test_every_io_module_serves_every_slot():
    for r in [*_of("fabric"), *_of("storagefabric"), *_of("distribution")]:
        assert (r.y, r.h) == (STRIP_Y, STRIP_H), r.id
        assert _lanes_crossed(r) == set(SLOTS), r.id


def test_fabric_modules_come_in_matched_pairs():
    for kind in ("fabric", "storagefabric"):
        assert len({(r.w, r.h) for r in _of(kind)}) == 1, kind


def test_the_array_is_outside_and_beyond_fabric_c():
    san = BY_ID["san"]
    assert all(r.x + r.w <= san.x for r in ANATOMY.regions if r.id != "san" and r.kind != "power")
    assert all(iom.x + iom.w < san.x for iom in _of("storagefabric"))


def test_the_shared_plant_lies_below_every_lane():
    floor = max(LANE_Y.values()) + LANE_H
    for r in [*_of("cooling"), *_of("power")]:
        assert r.y >= floor, r.id
    span = sum(r.w for r in [*_of("cooling"), *_of("power")])
    assert span >= 0.9 * ANATOMY.width


def test_no_product_photos_only_the_credited_schematic():
    assert all(r.photo is None for r in ANATOMY.regions)
    photo = ANATOMY.photo
    assert photo is not None and photo.url.startswith("/")
    assert "not a Dell product image" in photo.credit
    assert (PUBLIC / photo.url.lstrip("/")).is_file()


def test_sources_are_listed_and_say_which_were_not_opened():
    assert len(ANATOMY.sources) >= 5
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)
    assert any("Not opened" in s.label for s in ANATOMY.sources)


def test_the_overview_names_the_companions():
    for name in ("PhysicsMX7000", "C6600"):
        assert name in ANATOMY.overview
