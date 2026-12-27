"""Geometry and provenance of the R670 block map."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import devices, simulate


def _boxes():
    return {r.id: r for r in ANATOMY.regions}


def test_region_ids_unique_and_inside_the_map():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))
    for r in ANATOMY.regions:
        assert r.x >= 0 and r.y >= 0 and r.x + r.w <= ANATOMY.width + 1e-9 and r.y + r.h <= ANATOMY.height + 1e-9, r.id


def test_no_two_regions_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for c in rs[i + 1:]:
            ox = min(a.x + a.w, c.x + c.w) - max(a.x, c.x)
            oy = min(a.y + a.h, c.y + c.h) - max(a.y, c.y)
            assert ox <= 1e-9 or oy <= 1e-9, (a.id, c.id)


def test_every_device_of_every_order_is_on_the_map():
    known = _boxes()
    for riser in ("rc5", "rc6"):
        for d in devices(20, 2, riser):
            assert d.id in known, d.id


def test_the_upi_link_sits_between_the_processors():
    b = _boxes()
    assert b["cpu-0"].x + b["cpu-0"].w < b["upi"].x < b["upi"].x + b["upi"].w < b["cpu-1"].x


def test_front_bays_at_the_front_slots_at_the_rear():
    b = _boxes()
    assert all(b[f"bay-{n:02d}"].y > b["fans"].y for n in range(1, 21))
    assert all(b[s].y < b["cpu-0"].y for s in ("slot-1", "slot-4", "ocp-a", "ocp-b"))


def test_every_lit_region_has_a_description():
    known = _boxes()
    for s in simulate():
        for rid in s.active_regions:
            assert known[rid].description.strip()


def test_third_party_sources_are_labelled():
    for s in ANATOMY.sources:
        if "dell.com" not in s.url and "intel.com" not in s.url:
            assert "third-party" in s.label
