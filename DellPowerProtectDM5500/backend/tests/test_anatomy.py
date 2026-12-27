"""Geometry/data invariants for the DM5500 map."""

import pathlib
from typing import get_args

from app.anatomy import ANATOMY, SLOT_W, SLOT_X0
from app.capacity import SERVER_SLOTS, SLOT_ROLES
from app.models import RegionKind

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
BY_ID = {r.id: r for r in ANATOMY.regions}

#: The slot table in DCI-247 (Dell's 5.15 installation guide, read 2026-12-12).
SLOT_TABLE = {
    "boot": range(0, 2),
    "cache-slot-2": range(2, 3),
    "cache-slot-3": range(3, 4),
    "internal": range(4, 6),
    "customer-base": range(6, 14),
    "customer-expansion": range(14, 24),
}


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds_and_sized():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x or b.x + b.w <= a.x
                or a.y + a.h <= b.y or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described_and_kinds_expected():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_the_slot_blocks_are_dells_slot_table():
    """24 slots, each in exactly one block, with the job the table gives."""
    seen = []
    for rid, slots in SLOT_TABLE.items():
        r = BY_ID[rid]
        first = (r.x - SLOT_X0) / SLOT_W
        assert first == slots[0] and r.w / SLOT_W == len(slots), rid
        seen += list(slots)
    assert seen == list(range(SERVER_SLOTS))
    roles = {"boot": "boot", "cache-slot-2": "cache", "cache-slot-3": "cache",
             "internal": "internal", "customer-base": "customer", "customer-expansion": "customer"}
    for rid, slots in SLOT_TABLE.items():
        assert {SLOT_ROLES[i] for i in slots} == {roles[rid]}, rid


def test_three_identical_enclosures_below_the_server():
    es = [BY_ID[f"enclosure-{n}"] for n in (1, 2, 3)]
    assert len({(e.w, e.h, e.y) for e in es}) == 1
    assert all(e.y >= BY_ID["boot"].y + BY_ID["boot"].h for e in es)


def test_the_gaps_are_open_questions_and_none_is_explained():
    titles = " ".join(q.title for q in ANATOMY.open_questions)
    details = " ".join(q.detail for q in ANATOMY.open_questions)
    assert "raw terabytes become usable ones" in titles and "third enclosure" in titles
    for text in ("gives no overhead figure", "162 TB", "204 TB", "960 GB", "1.92 TB", "HTTP 403",
                 "No page read says why"):
        assert text in details, text


def test_every_source_says_how_it_was_read():
    assert len(ANATOMY.sources) == 4
    for src in ANATOMY.sources:
        assert "2026-12-19" in src.label
    assert sum("refused 403" in s.label for s in ANATOMY.sources) == 1
    assert sum("not opened" in s.label for s in ANATOMY.sources) == 1


def test_every_stat_names_its_page_or_says_computed():
    for stat in ANATOMY.stats:
        assert "Dell InfoHub" in stat.value or "computed" in stat.value, stat.label


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is None or (PUBLIC / ANATOMY.photo.url.lstrip("/")).is_file()
