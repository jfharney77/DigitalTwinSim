"""Geometry and data invariants for the DDR5 RDIMM block map."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.product import DEVICES, JEDEC_JESD79_5, RAMBUS_BLOG, RAMBUS_CHIPSET

KIND = {r.id: r.kind for r in ANATOMY.regions}


def _count(kind: str) -> int:
    return sum(r.kind == kind for r in ANATOMY.regions)


def test_every_region_fits_the_map_and_ids_are_unique():
    assert len({r.id for r in ANATOMY.regions}) == len(ANATOMY.regions)
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_no_two_regions_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            apart = a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y
            assert apart, f"{a.id} overlaps {b.id}"


def test_the_parts_are_the_ones_rambus_names():
    """One PMIC, one SPD hub plus two sensors, one shared RCD, two of everything per subchannel."""
    assert {k: _count(k) for k in ("power", "management", "buffer", "memory", "ecc-memory", "connector")} == {
        "power": 1, "management": 3, "buffer": 1, "memory": 2, "ecc-memory": 2, "connector": 2}


def test_subchannel_a_is_left_of_the_rcd_and_b_right_of_it():
    by = {r.id: r for r in ANATOMY.regions}
    rcd = by["rcd"]
    for side in ("a", "b"):
        for kind in ("dram", "ecc", "edge"):
            r = by[f"{kind}-{side}"]
            centre = r.x + r.w / 2
            assert (centre < rcd.x) if side == "a" else (centre > rcd.x + rcd.w), r.id


def test_the_device_count_is_two_subchannels_of_two_ranks_of_ten():
    assert DEVICES == 2 * 2 * (32 // 4 + 8 // 4) == 40


def test_sources_say_which_were_read():
    assert [s.url for s in ANATOMY.sources] == [RAMBUS_BLOG, RAMBUS_CHIPSET, JEDEC_JESD79_5]
    assert "not read" in ANATOMY.sources[2].label
    assert all("read 2026-12-21" in s.label for s in ANATOMY.sources[:2])
