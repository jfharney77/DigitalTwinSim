"""Geometry and data invariants for the schematic."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind
from app.profiles import DELL

BY_ID = {r.id: r for r in ANATOMY.regions}


def test_ids_unique_bounds_and_no_overlap():
    rs = ANATOMY.regions
    assert len({r.id for r in rs}) == len(rs)
    for i, a in enumerate(rs):
        assert a.w > 0 and a.h > 0 and a.description.strip(), a.id
        assert 0 <= a.x and a.x + a.w <= ANATOMY.width, a.id
        assert 0 <= a.y and a.y + a.h <= ANATOMY.height, a.id
        for b in rs[i + 1:]:
            assert (a.x + a.w <= b.x or b.x + b.w <= a.x
                    or a.y + a.h <= b.y or b.y + b.h <= a.y), f"{a.id} overlaps {b.id}"


def test_every_kind_is_drawn():
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_two_equal_memory_slots_as_the_manual_gives():
    slots = [r for r in ANATOMY.regions if r.kind == "memory"]
    assert len(slots) == DELL["slots"] == 2
    a, b = slots
    assert (a.w, a.h, a.x) == (b.w, b.h, b.x)


def test_the_graphics_sit_between_the_processor_and_the_slots():
    soc, gpu, slot = BY_ID["soc"], BY_ID["gpu"], BY_ID["dimm-a"]
    assert soc.x + soc.w <= gpu.x and gpu.x + gpu.w < slot.x
    # Room for the two channel lines the view draws between them.
    assert slot.x - (gpu.x + gpu.w) >= 10


def test_stats_and_sources_name_their_owner():
    assert ANATOMY.sources and ANATOMY.stats and ANATOMY.overview.strip()
    for s in ANATOMY.stats:
        assert "Dell" in s.label or "Intel" in s.label, s.label
    assert "schematic" in ANATOMY.name


def test_the_copy_states_no_layout_it_did_not_read():
    text = " ".join(r.description for r in ANATOMY.regions)
    assert "was not read" in BY_ID["dimm-a"].description
    assert "32 GB" not in text
