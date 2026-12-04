"""Geometry and ledger invariants for the Vera Rubin NVL72 compute-tray
drawing. The geometry carries the one idea: every module touches the
midplane, so there is no gap for a cable to cross."""

from __future__ import annotations

import pytest

from app.anatomy import (
    ANATOMY,
    BY_ID,
    CONNECTIONS,
    FACEPLATE,
    FRONT_BAY_IDS,
    INTERNAL,
    MODULE_IDS,
    NIC_IDS,
    RACK_MATES,
    SUPERCHIP_IDS,
    cables_in,
    join_of,
    scope_of,
)
from app.models import BACKBONE_KINDS, OUTSIDE_KINDS

EXPECTED_KINDS = {
    "midplane", "compute", "network", "dpu", "storage", "management",
    "power", "liquid", "rackpower", "rackspine", "rackcoolant", "fabric",
}
REGIONS = ANATOMY.regions
IN_TRAY = [r for r in REGIONS if r.in_tray]
OUTSIDE = [r for r in REGIONS if not r.in_tray]
MID = BY_ID["midplane"]
RAIL = BY_ID["liquid-rail"]


def _overlap(a, b) -> bool:
    return a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h


def test_ids_unique_and_inside_the_map():
    ids = [r.id for r in REGIONS]
    assert len(ids) == len(set(ids))
    for r in REGIONS:
        assert r.w > 0 and r.h > 0
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id
        assert r.label and r.description.strip()


def test_no_two_regions_overlap():
    for i, a in enumerate(REGIONS):
        for b in REGIONS[i + 1:]:
            assert not _overlap(a, b), (a.id, b.id)


def test_every_kind_is_exercised_and_the_counts_are_nvidias():
    assert {r.kind for r in REGIONS} == EXPECTED_KINDS
    count = lambda k: sum(1 for r in REGIONS if r.kind == k)  # noqa: E731
    assert count("midplane") == 1 and count("liquid") == 1
    assert count("compute") == 2      # two superchips per tray (NVIDIA)
    assert count("network") == 8      # eight ConnectX-9 (NVIDIA)
    assert count("dpu") == 1          # one BlueField-4 (NVIDIA)
    assert count("power") == count("storage") == count("management") == 1
    for k in OUTSIDE_KINDS:
        assert count(k) == 1


def test_inside_and_outside_follow_the_kind():
    for r in REGIONS:
        assert r.in_tray == (r.kind not in OUTSIDE_KINDS), r.id


def test_every_module_touches_the_midplane():
    """The one idea, in space: each module's edge is the midplane's edge
    and its height lies within the midplane's. No gap for a cable."""
    for mid in MODULE_IDS:
        m = BY_ID[mid]
        front = m.x + m.w == MID.x
        rear = m.x == MID.x + MID.w
        assert front or rear, f"{mid} does not abut the midplane"
        assert MID.y <= m.y and m.y + m.h <= MID.y + MID.h, mid


def test_the_midplane_sits_between_the_front_bays_and_the_rear_modules():
    for fid in FRONT_BAY_IDS:
        assert BY_ID[fid].x + BY_ID[fid].w <= MID.x
    for rid in SUPERCHIP_IDS + ["power-board", "liquid-rail"]:
        assert BY_ID[rid].x >= MID.x + MID.w
    assert MID.h > MID.w * 5  # a strip across the tray, not a block


def test_the_front_bays_are_uniform_slots():
    bays = [BY_ID[i] for i in FRONT_BAY_IDS]
    assert len({(b.x, b.w, b.h) for b in bays}) == 1
    ys = [b.y for b in bays]
    assert ys == sorted(ys) and len(set(ys)) == len(ys)
    for a, b in zip(bays, bays[1:]):
        assert a.y + a.h == b.y


def test_the_superchip_modules_are_twins_either_side_of_the_coolant_rail():
    a, b = BY_ID["superchip-a"], BY_ID["superchip-b"]
    assert (a.w, a.h, a.x) == (b.w, b.h, b.x)
    assert a.y + a.h == RAIL.y and RAIL.y + RAIL.h == b.y
    assert RAIL.x == a.x and RAIL.w == a.w
    assert a.w * a.h > max(r.w * r.h for r in IN_TRAY if r.kind not in ("compute",))


def test_the_rack_is_behind_the_tray_and_the_fabric_in_front():
    x0 = min(r.x for r in IN_TRAY)
    x1 = max(r.x + r.w for r in IN_TRAY)
    for r in OUTSIDE:
        if r.kind == "fabric":
            assert r.x + r.w < x0, r.id
        else:
            assert r.x > x1, r.id


def test_scope_and_join_are_derived_from_the_ends():
    for c in CONNECTIONS:
        assert c.scope == scope_of(c.source, c.target), c.id
        assert c.join == join_of(c.scope, c.carrier, BY_ID[c.target].kind), c.id
        assert c.media, c.id


def test_every_internal_join_is_a_blind_mate_to_the_backbone():
    assert len(INTERNAL) == 16
    for c in INTERNAL:
        assert c.join == "blindmate"
        assert BY_ID[c.target].kind in BACKBONE_KINDS
        assert BY_ID[c.source].kind not in BACKBONE_KINDS
        assert cables_in(c, "midplane") == 0
    electrical = [c for c in INTERNAL if c.carrier == "electrical"]
    assert sorted(c.source for c in electrical) == sorted(MODULE_IDS)
    assert all(c.target == "midplane" for c in electrical)
    fluid = [c for c in INTERNAL if c.carrier == "fluid"]
    assert sorted(c.source for c in fluid) == sorted(SUPERCHIP_IDS)
    assert all(c.target == "liquid-rail" for c in fluid)


def test_a_module_to_module_join_cannot_be_constructed():
    """Two modules joined directly would be a cable by another name."""
    with pytest.raises(ValueError):
        scope_of("nic-1", "superchip-a")
    with pytest.raises(ValueError):
        scope_of("midplane", "nic-1")
    with pytest.raises(ValueError):
        scope_of("rack-busbar", "rack-spine")
    with pytest.raises(ValueError):
        scope_of("fabric", "nic-1")


def test_the_edge_is_four_rack_mates_and_nine_faceplate_cables():
    assert sorted(c.target for c in RACK_MATES) == [
        "rack-busbar", "rack-coolant", "rack-spine", "rack-spine",
    ]
    assert sorted(c.source for c in FACEPLATE) == sorted(NIC_IDS + ["dpu"])
    assert all(c.target == "fabric" and c.join == "cable" for c in FACEPLATE)
    # The two designs differ only inside the tray.
    for c in RACK_MATES + FACEPLATE:
        kind = BY_ID[c.target].kind
        assert join_of(c.scope, c.carrier, kind, "cabled") == join_of(c.scope, c.carrier, kind, "midplane")


def test_the_cabled_design_turns_every_internal_join_into_cables_or_hoses():
    for c in INTERNAL:
        j = join_of(c.scope, c.carrier, BY_ID[c.target].kind, "cabled")
        assert j == ("cable" if c.carrier == "electrical" else "hose")
    with pytest.raises(ValueError):
        join_of("internal", "electrical", "midplane", "wireless")


def test_photos_are_local_and_credited_and_sources_present():
    assert ANATOMY.photo is None
    # Region photographs come through the image pipeline (images.json,
    # photos.lock.json): local files, always credited.
    for r in REGIONS:
        if r.photo is not None:
            assert r.photo.url.startswith("/photos/"), r.id
            assert r.photo.credit.strip(), r.id
    assert len(ANATOMY.sources) >= 5
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)
    assert ANATOMY.vendor == "NVIDIA"


def test_the_copy_says_whose_claims_they_are():
    text = ANATOMY.overview
    assert "NVIDIA" in text and "NVL144" in text and "NVL72" in text
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "NVIDIA" in stats["Assembly time"]
    assert "illustrative" in stats["This drawing"]


def test_documented_departures_are_stated_in_the_copy():
    """The November 2026 source pass found documentation the drawing departs
    from (NVIDIA's MGX 1.2 specification at OCP: three front bays, a
    manifold-and-midplane assembly, liquid to the front bays) and one
    statement that replaced a reading (the tray is taken offline for
    maintenance). The copy has to say so, not only the README."""
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "offline" in stats["Service"] and "NVIDIA" in stats["Service"]
    assert "three front bays" in stats["This drawing"]
    assert "shipped" in stats["Status"]
    assert "three wide front bays" in ANATOMY.overview
    by_id = {r.id: r for r in ANATOMY.regions}
    assert "manifold and midplane assembly" in by_id["liquid-rail"].description
    assert "three wide front bays" in by_id["nic-1"].description


def test_the_100_minutes_is_not_attributed_to_nvidia_alone():
    """About 100 minutes comes from StorageReview's launch report; NVIDIA's
    own written figures differ. The stat that carries it names its source."""
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "StorageReview" in stats["Reported figure"]
    assert "1.5 hours" in stats["NVIDIA's other figures"]
    assert "one minute" in stats["NVIDIA's other figures"]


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
