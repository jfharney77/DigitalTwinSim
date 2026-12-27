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
    BAY_DPUS,
    BAY_NICS,
    BAY_WIDTH_MM,
    FRONT_BAY_IDS,
    INTERNAL,
    MODULE_IDS,
    NICS,
    RACK_MATES,
    SUPERCHIP_IDS,
    cables_in,
    join_of,
    scope_of,
)
from app.models import BACKBONE_KINDS, CHASSIS_KINDS, OUTSIDE_KINDS

EXPECTED_KINDS = {
    "midplane", "compute", "network", "dpu",
    "power", "liquid", "rackpower", "rackspine", "rackcoolant", "fabric",
}
REGIONS = ANATOMY.regions
IN_TRAY = [r for r in REGIONS if r.in_tray]
OUTSIDE = [r for r in REGIONS if not r.in_tray]
MID = BY_ID["midplane"]
RUN = BY_ID["manifold"]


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


def test_every_kind_is_exercised_and_the_part_list_is_the_specifications():
    """MGX 1.2 section 5.5, Figure 20: dual HPMs, one manifold and midplane
    assembly, and a Bay B, Bay C, Bay B front. NVIDIA's device totals (eight
    ConnectX-9, one BlueField-4) are divided among the bays by the twin."""
    assert {r.kind for r in REGIONS} == EXPECTED_KINDS
    count = lambda k: sum(1 for r in REGIONS if r.kind == k)  # noqa: E731
    assert count("midplane") == 1     # one manifold and midplane assembly
    assert count("compute") == 2      # two superchips per tray (NVIDIA; dual HPMs)
    assert count("network") + count("dpu") == len(FRONT_BAY_IDS) == 3
    assert [BAY_WIDTH_MM[b] for b in FRONT_BAY_IDS] == [130, 164, 130]
    assert sum(BAY_NICS.values()) == NICS == 8   # eight ConnectX-9 (NVIDIA)
    assert sum(BAY_DPUS.values()) == 1           # one BlueField-4 (NVIDIA)
    assert count("power") == count("liquid") == 1  # chassis: busbar clip, manifold run
    for k in OUTSIDE_KINDS:
        assert count(k) == 1


def test_no_part_without_a_source_is_drawn():
    """The first build drew a power entry board, a storage module, a
    management module and eleven single-card slots. None is in a source for
    this tray; DCI-020 removed them."""
    ids = {r.id for r in REGIONS}
    assert not ids & {"power-board", "ssd", "bmc", "liquid-rail"}
    assert not any(i.startswith("nic-") for i in ids)
    assert len(MODULE_IDS) == 5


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
    for rid in SUPERCHIP_IDS + ["busbar-clip", "manifold"]:
        assert BY_ID[rid].x >= MID.x + MID.w
    assert MID.h > MID.w * 5  # a strip across the tray, not a block


def test_the_front_bays_are_bay_b_bay_c_bay_b():
    """Three bays stacked across the tray's width with no gap, the outer two
    alike and the centre one wider, in about the published 130 : 164 : 130."""
    left, centre, right = (BY_ID[i] for i in FRONT_BAY_IDS)
    assert (left.x, left.w, left.h) == (right.x, right.w, right.h)
    assert (centre.x, centre.w) == (left.x, left.w)
    assert left.y + left.h == centre.y and centre.y + centre.h == right.y
    assert centre.h > left.h
    assert abs(centre.h / left.h - 164 / 130) < 0.02
    assert (left.kind, centre.kind, right.kind) == ("network", "dpu", "network")


def test_the_superchip_modules_are_twins_side_by_side():
    """Dual HPMs, edge to edge: no coolant rail runs between them. The
    manifold run to the rear couplings starts at the assembly."""
    a, b = BY_ID["superchip-a"], BY_ID["superchip-b"]
    assert (a.w, a.h, a.x) == (b.w, b.h, b.x)
    assert a.y + a.h == b.y
    assert RUN.x == MID.x + MID.w and MID.y <= RUN.y and RUN.y + RUN.h <= MID.y + MID.h
    assert a.w * a.h > max(r.w * r.h for r in IN_TRAY if r.kind not in ("compute",))


def test_chassis_parts_are_not_modules():
    """The busbar clip and the manifold run are fixed in the chassis: in the
    tray, never seated, and never the module end of an internal join."""
    chassis = [r.id for r in REGIONS if r.kind in CHASSIS_KINDS]
    assert sorted(chassis) == ["busbar-clip", "manifold"]
    assert not set(chassis) & set(MODULE_IDS)
    assert not any(c.source in chassis or c.target in chassis for c in INTERNAL)
    with pytest.raises(ValueError):
        scope_of("busbar-clip", "midplane")
    with pytest.raises(ValueError):
        scope_of("bay-left", "manifold")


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
    assert len(INTERNAL) == 10
    for c in INTERNAL:
        assert c.join == "blindmate"
        assert BY_ID[c.target].kind in BACKBONE_KINDS
        assert BY_ID[c.source].kind not in BACKBONE_KINDS
        assert cables_in(c, "midplane") == 0
    electrical = [c for c in INTERNAL if c.carrier == "electrical"]
    assert sorted(c.source for c in electrical) == sorted(MODULE_IDS)
    assert all(c.target == "midplane" for c in electrical)
    # "IO and management signals between modules and HPMs" (MGX 1.2).
    assert all(c.media == ["data", "management"] for c in electrical)
    fluid = [c for c in INTERNAL if c.carrier == "fluid"]
    # The specification's front bays take liquid too, not only the HPMs.
    assert sorted(c.source for c in fluid) == sorted(MODULE_IDS)
    assert all(c.target == "midplane" for c in fluid)


def test_no_power_join_is_counted_inside_the_tray():
    """The specification text does not describe the tray's internal power
    path, so the ledger holds none, and the copy says so."""
    assert not any("power" in c.media for c in INTERNAL)
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "busbar clip" in stats["Not counted"]
    assert "not published" in BY_ID["busbar-clip"].description


def test_a_module_to_module_join_cannot_be_constructed():
    """Two modules joined directly would be a cable by another name."""
    with pytest.raises(ValueError):
        scope_of("bay-left", "superchip-a")
    with pytest.raises(ValueError):
        scope_of("midplane", "bay-left")
    with pytest.raises(ValueError):
        scope_of("rack-busbar", "rack-spine")
    with pytest.raises(ValueError):
        scope_of("fabric", "bay-left")


def test_the_edge_is_four_rack_mates_and_nine_faceplate_cables():
    assert sorted(c.target for c in RACK_MATES) == [
        "rack-busbar", "rack-coolant", "rack-spine", "rack-spine",
    ]
    per_bay = {b: sum(1 for c in FACEPLATE if c.source == b) for b in FRONT_BAY_IDS}
    assert per_bay == {b: BAY_NICS[b] + BAY_DPUS[b] for b in FRONT_BAY_IDS}
    assert list(per_bay.values()) == [4, 1, 4] and len(FACEPLATE) == 9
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


def test_the_copy_says_what_is_the_specifications_and_what_is_the_twins():
    """DCI-020 rebuilt the drawing on NVIDIA's MGX 1.2 specification at OCP
    (three front bays, a manifold and midplane assembly, liquid to the front
    bays). The copy has to say what that document supplies, that it does not
    name Vera Rubin, and what is still the twin's: the split of the cards
    among the bays. One statement replaced a reading in November 2026 (the
    tray is taken offline for maintenance) and stays."""
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "offline" in stats["Service"] and "NVIDIA" in stats["Service"]
    assert "3 front bays" in stats["Tray layout drawn"]
    assert "does not name Vera Rubin" in stats["Tray layout drawn"]
    assert "shipped" in stats["Status"]
    assert "three front bays" in ANATOMY.overview
    assert "does not name Vera Rubin" in ANATOMY.overview
    by_id = {r.id: r for r in ANATOMY.regions}
    assert "manifold and midplane assembly" in by_id["midplane"].description
    for bay in FRONT_BAY_IDS:
        assert "has not published" in by_id[bay].description, bay


def test_the_100_minutes_is_not_attributed_to_nvidia_alone():
    """About 100 minutes comes from StorageReview's launch report; NVIDIA's
    own written figures differ. The stat that carries it names its source."""
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "StorageReview" in stats["Reported figure"]
    assert "illustrative" in stats["The twin's times"]
    assert "Neither is NVIDIA's" in stats["The twin's times"]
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
