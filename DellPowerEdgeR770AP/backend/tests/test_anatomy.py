"""Geometry/data invariants for the PowerEdge R770AP block map."""

from typing import get_args

from app.anatomy import ANATOMY, SLOT_GAP, SLOT_W, cpu_x
from app.engine import slot_id
from app.memory import CHANNELS_PER_SOCKET, SLOTS_TOTAL
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BOXES = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds():
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x + 1e-9 or b.x + b.w <= a.x + 1e-9
                or a.y + a.h <= b.y or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described_and_kinds_expected():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_two_sockets_and_twenty_four_slots_with_no_pairs():
    """Every slot is a channel: 24 slots, all the same kind and size, and
    the gap between neighbours is the same everywhere in a bank (no pairs)."""
    assert len(_of("cpu")) == 2 and len(_of("power")) == 2
    slots = _of("dimm")
    assert len(slots) == SLOTS_TOTAL == 24
    assert {(r.w, r.h) for r in slots} == {(SLOT_W, slots[0].h)}
    assert {r.id for r in slots} == {slot_id(s, c) for s in (1, 2) for c in range(1, CHANNELS_PER_SOCKET + 1)}
    for socket in (1, 2):
        for start in (1, 7):
            bank = [BOXES[slot_id(socket, c)] for c in range(start, start + 6)]
            gaps = {round(b.x - (a.x + a.w), 3) for a, b in zip(bank, bank[1:])}
            assert gaps == {SLOT_GAP}


def test_each_socket_is_flanked_by_its_own_twelve_slots():
    for socket in (1, 2):
        cpu = BOXES[f"cpu-{socket}"]
        assert cpu.x == cpu_x(socket)
        left = BOXES[slot_id(socket, 6)]
        right = BOXES[slot_id(socket, 7)]
        assert left.x + left.w < cpu.x < cpu.x + cpu.w < right.x


def test_stats_and_sources_name_the_ceiling_and_the_mrdimm_omission():
    values = " ".join(s.value for s in ANATOMY.stats)
    assert "614.4 GB/s" in values and "4.80 GB/s" in values and "4.76" in values
    assert "RDIMM only" in values and "MRDIMM" in values
    urls = [s.url for s in ANATOMY.sources]
    assert "https://www.dell.com/en-us/shop/ipovw/poweredge-r770ap" in urls
