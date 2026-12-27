"""Geometry and provenance of the HS5610 block map."""

from __future__ import annotations

from app.anatomy import ANATOMY, DIMM_IDS
from app.engine import simulate


def _boxes():
    return {r.id: r for r in ANATOMY.regions}


def test_region_ids_unique_and_inside_the_map():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))
    for r in ANATOMY.regions:
        assert r.x >= 0 and r.y >= 0 and r.w > 0 and r.h > 0, r.id
        assert r.x + r.w <= ANATOMY.width + 1e-9 and r.y + r.h <= ANATOMY.height + 1e-9, r.id


def test_sixteen_dimm_slots_eight_per_processor():
    assert len(DIMM_IDS) == 16
    assert sum(1 for d in DIMM_IDS if d.startswith("dimm-a")) == 8
    assert sum(1 for r in ANATOMY.regions if r.kind == "cpu") == 2


def test_hot_aisle_on_top_cold_aisle_at_the_bottom():
    b = _boxes()
    assert b["hot-aisle"].y == 0
    assert b["cold-aisle"].y + b["cold-aisle"].h == ANATOMY.height
    for r in ANATOMY.regions:
        if r.kind != "airflow":
            assert b["hot-aisle"].y + b["hot-aisle"].h <= r.y, r.id
            assert r.y + r.h <= b["cold-aisle"].y, r.id


def test_power_lives_at_the_rear():
    b = _boxes()
    for rid in ("psu-1", "psu-2", "rail-bracket-1", "rail-bracket-2"):
        assert b[rid].y < b["cpu-1"].y, rid


def test_no_two_regions_overlap_except_the_aisles_frame():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for c in rs[i + 1:]:
            ox = min(a.x + a.w, c.x + c.w) - max(a.x, c.x)
            oy = min(a.y + a.h, c.y + c.h) - max(a.y, c.y)
            assert ox <= 1e-9 or oy <= 1e-9, (a.id, c.id)


def test_every_lit_region_has_a_description():
    known = _boxes()
    for s in simulate():
        for rid in s.active_regions:
            assert known[rid].description.strip()


def test_the_bmc_names_both_firmwares_and_claims_no_difference():
    bmc = _boxes()["bmc"]
    assert "iDRAC9" in bmc.description and "OpenBMC" in bmc.description
    assert "claims no feature difference" in bmc.description


def test_sources_are_dell_pages():
    urls = [s.url for s in ANATOMY.sources]
    assert all(u.startswith("https://www.dell.com/") for u in urls)
    assert any("blind-mate-rail-kit" in u for u in urls)
