"""Geometry/data invariants for the PowerEdge R6715 block map."""

from typing import get_args

from app.anatomy import ANATOMY, CHANNEL_GAP, PAIR_GAP, SLOT_W, channel_of
from app.engine import (
    CHANNEL_COUNT,
    CHANNEL_SLOTS,
    CHANNELS,
    MAX_CAPACITY_GB,
    SLOTS_TOTAL,
    TRACE_DIMM_GB,
    slot_id,
)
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


def test_regions_positive_size():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x + 1e-9
                or b.x + b.w <= a.x + 1e-9
                or a.y + a.h <= b.y
                or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_kinds_are_expected_set():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_one_socket_two_supplies_and_twenty_four_slots():
    assert len(_of("cpu")) == 1
    assert len(_of("power")) == 2
    assert len(_of("dimm")) == len(_of("mem")) == CHANNEL_COUNT == 12
    assert len(_of("dimm")) + len(_of("mem")) == SLOTS_TOTAL == 24
    for kind in EXPECTED_KINDS - {"cpu", "power", "dimm", "mem"}:
        assert len(_of(kind)) == 1, kind


def test_every_slot_dell_names_is_drawn_once():
    slots = {r.id for r in _of("dimm") + _of("mem")}
    assert slots == {slot_id(n) for n in range(1, SLOTS_TOTAL + 1)}
    for n in range(1, SLOTS_TOTAL + 1):
        assert BOXES[slot_id(n)].label == f"A{n}"


def test_the_first_slot_of_a_channel_is_white_tab_and_the_second_black():
    for channel, (first, second) in CHANNEL_SLOTS.items():
        assert BOXES[slot_id(first)].kind == "dimm", channel
        assert BOXES[slot_id(second)].kind == "mem", channel
        assert channel_of(first) == channel_of(second) == channel


def test_a_channel_is_drawn_as_an_adjacent_pair():
    """The one idea as geometry: the two slots that share a channel stand
    side by side, closer to each other than to any other slot."""
    assert PAIR_GAP < CHANNEL_GAP
    slots = _of("dimm") + _of("mem")
    for channel, (first, second) in CHANNEL_SLOTS.items():
        a, b = BOXES[slot_id(first)], BOXES[slot_id(second)]
        assert a.x < b.x, "the white-tab slot is drawn first"
        gap = b.x - (a.x + a.w)
        assert abs(gap - PAIR_GAP) < 1e-6, channel
        for other in slots:
            if other.id in (a.id, b.id):
                continue
            distance = min(abs(other.x - (b.x + b.w)), abs(a.x - (other.x + other.w)))
            assert distance >= CHANNEL_GAP - 1e-6, (channel, other.id)


def test_the_second_slot_is_not_drawn_as_a_lesser_one():
    sizes = {(r.w, r.h, r.y) for r in _of("dimm") + _of("mem")}
    assert len(sizes) == 1 and next(iter(sizes))[0] == SLOT_W


def test_the_slots_flank_the_one_processor_six_channels_a_side():
    (cpu,) = _of("cpu")
    left = [r for r in _of("dimm") + _of("mem") if r.x + r.w <= cpu.x]
    right = [r for r in _of("dimm") + _of("mem") if r.x >= cpu.x + cpu.w]
    assert len(left) == len(right) == SLOTS_TOTAL // 2
    assert {channel_of(int(r.id.removeprefix("slot-a"))) for r in left} == set(CHANNELS[:6])
    assert {channel_of(int(r.id.removeprefix("slot-a"))) for r in right} == set(CHANNELS[6:])
    # Nothing but slots and the processor in the memory row.
    top = min(r.y for r in left)
    bottom = max(r.y + r.h for r in left)
    for r in ANATOMY.regions:
        if r.kind in {"dimm", "mem", "cpu"}:
            continue
        assert r.y + r.h <= top or r.y >= bottom, f"{r.id} is in the memory row"
    assert top <= cpu.y and cpu.y + cpu.h <= bottom


def test_the_supplies_are_at_opposite_ends_of_the_rear():
    """Dell's rear view numbers PSU 1 first and PSU 2 last."""
    psus = sorted(_of("power"), key=lambda r: r.x)
    rear = [r for r in ANATOMY.regions if r.y < min(s.y for s in _of("dimm"))]
    assert psus[0].x == min(r.x for r in rear)
    assert psus[1].x + psus[1].w == max(r.x + r.w for r in rear)


def test_slot_labels_fit_the_renderer():
    """ServerView rotates a label into a tall narrow block only if the block
    is at least 3 units wide."""
    assert SLOT_W >= 3


def test_no_photographs():
    """None are licensed for this twin."""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.url


def test_the_illustrative_build_is_labelled_as_one():
    values = " ".join(s.value for s in ANATOMY.stats)
    assert "illustrative" in values.lower()
    assert f"{TRACE_DIMM_GB} GB" in values
    assert "not measurements" in values
    assert f"{MAX_CAPACITY_GB // 1024} TB" in values


def test_the_unopened_documents_say_so():
    unopened = [s for s in ANATOMY.sources if "delltechnologies.com/asset" in s.url]
    assert len(unopened) == 2
    for s in unopened:
        assert "not opened" in s.label


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
