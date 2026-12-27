"""Geometry/data invariants for the Pro Max with GB10 pair map."""

from typing import get_args

from app.anatomy import ANATOMY, MEMORY_BW_GBPS, PORT_GBYTES_PER_S, UNIT_MEMORY_GB
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BOXES = {r.id: r for r in ANATOMY.regions}
UNIT_A = [r for r in ANATOMY.regions if r.id.endswith("-a")]
UNIT_B = [r for r in ANATOMY.regions if r.id.endswith("-b")]


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _extent(regions):
    return min(r.x for r in regions), max(r.x + r.w for r in regions)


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


def test_two_of_everything_and_one_cable():
    """Two units, so two of every per-unit kind; and exactly one cable."""
    for kind in EXPECTED_KINDS - {"cable"}:
        assert len(_of(kind)) == 2, kind
    assert len(_of("cable")) == 1
    assert len(UNIT_A) == len(UNIT_B) == len(EXPECTED_KINDS) - 1
    assert len(ANATOMY.regions) == len(UNIT_A) + len(UNIT_B) + 1


def test_the_units_are_identical_mirror_twins():
    """Neither box is special: every region of the first has a twin in the
    second of the same kind and size, at the same height, mirrored about
    the map's centre line."""
    for a in UNIT_A:
        b = BOXES[a.id[:-2] + "-b"]
        assert (a.kind, a.w, a.h, a.y) == (b.kind, b.w, b.h, b.y), a.id
        assert abs((a.x + a.w / 2) + (b.x + b.w / 2) - ANATOMY.width) < 1e-9, a.id


def test_the_units_are_side_by_side_with_a_gap():
    a_lo, a_hi = _extent(UNIT_A)
    b_lo, b_hi = _extent(UNIT_B)
    assert a_hi < b_lo, "the first unit lies wholly left of the second"
    assert b_lo - a_hi >= 8, "the gap is wide enough to see what is in it"


def test_the_cable_is_the_only_thing_between_the_units():
    """The one idea as geometry. The gap between the two boxes holds the
    cable and nothing else — there is nowhere in the drawing a switch could
    be — and the cable runs exactly from one adapter to the other."""
    a_lo, a_hi = _extent(UNIT_A)
    b_lo, b_hi = _extent(UNIT_B)
    (cable,) = _of("cable")
    in_gap = [
        r for r in ANATOMY.regions
        if r.x < b_lo and r.x + r.w > a_hi and not (r.id.endswith("-a") or r.id.endswith("-b"))
    ]
    assert [r.id for r in in_gap] == ["cable"]
    nic_a, nic_b = BOXES["nic-a"], BOXES["nic-b"]
    assert cable.x == nic_a.x + nic_a.w and cable.x + cable.w == nic_b.x
    for nic in (nic_a, nic_b):
        assert nic.y <= cable.y and cable.y + cable.h <= nic.y + nic.h, "level with the ports"


def test_there_is_no_switch_in_the_drawing():
    assert "switch" not in EXPECTED_KINDS
    for r in ANATOMY.regions:
        assert "switch" not in r.id
        assert "switch" not in r.label.lower()


def test_each_adapter_sits_at_its_units_inner_edge():
    _, a_hi = _extent(UNIT_A)
    b_lo, _ = _extent(UNIT_B)
    assert BOXES["nic-a"].x + BOXES["nic-a"].w == a_hi
    assert BOXES["nic-b"].x == b_lo


def test_each_pool_spans_its_own_cpu_and_gpu_and_stops_at_its_box():
    """Unified memory inside a box: one pool covers both processors. Two
    address spaces across boxes: no region spans both units, the two pools
    above all. A band across both would be the GB300 twin's drawing, and
    would be false here."""
    for unit in (UNIT_A, UNIT_B):
        (mem,) = [r for r in unit if r.kind == "memory"]
        (cpu,) = [r for r in unit if r.kind == "cpu"]
        (gpu,) = [r for r in unit if r.kind == "gpu"]
        lo, hi = min(cpu.x, gpu.x), max(cpu.x + cpu.w, gpu.x + gpu.w)
        assert mem.x <= lo and mem.x + mem.w >= hi
        assert mem.y + mem.h <= min(cpu.y, gpu.y), "the pool sits over its chip"
        u_lo, u_hi = _extent(unit)
        assert u_lo <= mem.x and mem.x + mem.w <= u_hi
    _, a_hi = _extent(UNIT_A)
    b_lo, _ = _extent(UNIT_B)
    for r in ANATOMY.regions:
        if r.kind == "cable":
            continue
        assert not (r.x < a_hi and r.x + r.w > b_lo), f"{r.id} spans both units"


def test_the_cable_is_drawn_as_thin_as_it_is():
    """At 200 Gb/s the cable moves about 25 GB/s; a memory pool delivers
    273 GB/s to its own GPU. The cable's drawn thickness over a pool's is no
    more than that ratio, and the cable is the smallest region on the map."""
    (cable,) = _of("cable")
    pool = BOXES["memory-a"]
    assert cable.h / pool.h <= PORT_GBYTES_PER_S / MEMORY_BW_GBPS
    assert all(cable.w * cable.h < r.w * r.h for r in ANATOMY.regions if r is not cable)


def test_the_published_figures():
    assert (UNIT_MEMORY_GB, MEMORY_BW_GBPS, PORT_GBYTES_PER_S) == (128, 273, 25)


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/") and "//" not in p.url, "local files only"
            assert "not a Dell" in p.credit


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_the_parameter_claims_are_labelled_as_dells():
    """200B and 400B are Dell's claims and depend on precision; wherever the
    stats quote them they say so."""
    for s in ANATOMY.stats:
        if "200B" in s.value or "400B" in s.value:
            assert "Dell" in s.value and "bits" in s.value, s.value
    assert "Dell's claims" in ANATOMY.overview


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
