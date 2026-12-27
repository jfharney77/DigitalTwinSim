"""Geometry/data invariants for the MIG map. The geometry is the lesson:
only the host link, power, cooling and control sit outside a lane, block
widths are the slice counts in NVIDIA's profile table, and the memory blocks
add up to the whole GPU."""

from typing import get_args

from app.anatomy import (
    ANATOMY,
    GPU_MEMORY_GB,
    INSTANCES,
    L2_UNIT,
    LANE_H,
    LANE_Y,
    LAYOUT,
    MEM_UNIT,
    MEMORY_SLICES,
    PLACEMENTS,
    PROFILES,
    SM_SLICES,
    SM_UNIT,
)
from app.engine import instance_of
from app.models import PLANT_KINDS, GpuRegion, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
PER_INSTANCE_KINDS = EXPECTED_KINDS - set(PLANT_KINDS)


def _lanes_crossed(r) -> set[int]:
    return {
        i for i in INSTANCES
        if r.y < LANE_Y[i] + LANE_H and LANE_Y[i] < r.y + r.h
    }


def _region(rid: str) -> GpuRegion:
    return next(r for r in ANATOMY.regions if r.id == rid)


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds_and_positive():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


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
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_lanes_do_not_touch():
    ys = [LANE_Y[i] for i in INSTANCES]
    assert ys == sorted(ys)
    for a, b in zip(INSTANCES, INSTANCES[1:]):
        assert LANE_Y[a] + LANE_H < LANE_Y[b]


def test_everything_an_instance_owns_sits_inside_exactly_one_lane():
    """An instance's SMs, cache banks, memory and engines are drawn wholly
    inside its own lane: nothing it owns reaches into a neighbour's."""
    for r in ANATOMY.regions:
        if r.kind in PLANT_KINDS:
            continue
        idx = instance_of(r.id)
        assert idx in INSTANCES, f"{r.id} is not shared and belongs to no instance"
        assert LANE_Y[idx] <= r.y and r.y + r.h <= LANE_Y[idx] + LANE_H, r.id
        assert _lanes_crossed(r) == {idx}, r.id


def test_everything_that_crosses_a_lane_boundary_is_host_power_or_cooling():
    """The lesson the other way round: every shape that touches more than
    one lane is the host link, the power delivery or the heat sink, and
    each of those touches all four."""
    crossers = [r for r in ANATOMY.regions if len(_lanes_crossed(r)) > 1]
    assert {r.kind for r in crossers} == {"host", "power", "cooling"}
    for r in crossers:
        assert _lanes_crossed(r) == set(INSTANCES), f"{r.id} serves only some"
        assert instance_of(r.id) is None


def test_one_of_each_shared_thing():
    for kind in PLANT_KINDS:
        assert sum(1 for r in ANATOMY.regions if r.kind == kind) == 1, kind


def test_every_instance_has_one_of_each_thing_it_owns():
    for idx in INSTANCES:
        kinds = sorted(r.kind for r in ANATOMY.regions if instance_of(r.id) == idx)
        assert kinds == sorted(PER_INSTANCE_KINDS), f"instance {idx}: {kinds}"


def test_the_control_block_is_outside_every_lane():
    """The configuration is written once and is in no instance's data path:
    it is drawn above the lanes and touches none of them."""
    control = next(r for r in ANATOMY.regions if r.kind == "control")
    assert _lanes_crossed(control) == set()
    assert control.y + control.h <= LANE_Y[1]


def test_the_shared_strips_sit_left_of_every_lane_block():
    plant = [r for r in ANATOMY.regions if r.kind in {"host", "power", "cooling"}]
    owned = [r for r in ANATOMY.regions if r.kind in PER_INSTANCE_KINDS]
    assert max(r.x + r.w for r in plant) <= min(r.x for r in owned)


def test_each_lane_reads_compute_cache_memory_engines():
    for idx in INSTANCES:
        sm, l2, mem, eng = (
            _region(f"{p}-i{idx}") for p in ("sm", "l2", "mem", "engine")
        )
        assert sm.x + sm.w <= l2.x and l2.x + l2.w <= mem.x
        assert mem.x + mem.w <= eng.x


# --- the slice arithmetic ----------------------------------------------------


def test_region_slices_match_the_profile_table():
    for idx in INSTANCES:
        p = PROFILES[LAYOUT[idx]["profile"]]
        assert _region(f"sm-i{idx}").sm_slices == p["sm"]
        assert _region(f"mem-i{idx}").memory_slices == p["mem"]
        assert _region(f"l2-i{idx}").l2_eighths == p["l2"]


def test_block_widths_are_the_slice_counts():
    """A block's width on the map is its size in NVIDIA's table, so the 1g
    instance's compute and cache are visibly half the others'."""
    for idx in INSTANCES:
        sm, l2, mem = (_region(f"{p}-i{idx}") for p in ("sm", "l2", "mem"))
        assert sm.w == SM_UNIT * sm.sm_slices
        assert l2.w == L2_UNIT * l2.l2_eighths
        assert mem.w == MEM_UNIT * mem.memory_slices
    assert _region("sm-i4").w * 2 == _region("sm-i1").w
    assert _region("mem-i4").w == _region("mem-i1").w


def test_the_memory_blocks_add_up_to_the_whole_gpu_exactly():
    """The ledger, on the map: eight of eight memory slices, 80 of 80 GB,
    seven of seven SM slices. Nothing left over, nothing counted twice."""
    regions = ANATOMY.regions
    assert sum(r.memory_slices for r in regions) == MEMORY_SLICES == 8
    assert sum(r.sm_slices for r in regions) == SM_SLICES == 7
    gb = sum(PROFILES[LAYOUT[i]["profile"]]["gb"] for i in INSTANCES)
    assert gb == GPU_MEMORY_GB == 80
    for r in regions:
        if r.kind != "memory":
            assert r.memory_slices == 0, r.id
        if r.kind != "compute":
            assert r.sm_slices == 0, r.id


def test_the_cache_does_not_close_and_the_map_says_so():
    """NVIDIA's table gives 1g.20gb one eighth of the L2 with two memory
    slices, so this layout assigns seven eighths."""
    assert sum(r.l2_eighths for r in ANATOMY.regions) == 7


def test_every_instance_sits_at_a_valid_placement_and_none_overlap():
    """Profiles start only where the guide's placement listing allows, and
    the four spans tile memory-slice positions 0 to 7."""
    taken: list[int] = []
    for idx in INSTANCES:
        profile, start = LAYOUT[idx]["profile"], LAYOUT[idx]["start"]
        assert start in PLACEMENTS[profile], f"instance {idx}"
        taken += range(start, start + PROFILES[profile]["mem"])
    assert sorted(taken) == list(range(MEMORY_SLICES))


def test_seven_small_instances_would_leave_a_memory_slice_unused():
    """Why the map does not draw the seven-way cut: 1g.10gb may start at
    positions 0 to 6 only, so seven of them hold seven memory slices."""
    assert max(PLACEMENTS["1g.10gb"]) == 6
    assert 7 * PROFILES["1g.10gb"]["mem"] == MEMORY_SLICES - 1
    assert 7 * PROFILES["1g.10gb"]["sm"] == SM_SLICES


def test_profile_table_is_internally_consistent():
    for name, p in PROFILES.items():
        sm, _, rest = name.partition("g.")
        assert int(sm) == p["sm"], name
        assert int(rest.removesuffix("gb")) == p["gb"], name
        assert p["gb"] * MEMORY_SLICES == p["mem"] * GPU_MEMORY_GB, name
        assert set(PLACEMENTS) == set(PROFILES)


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/"), "photos are local files only"


def test_the_illustration_exists_and_is_credited_as_ours():
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    assert ANATOMY.photo is not None
    assert (public / ANATOMY.photo.url.lstrip("/")).is_file()
    assert "not an NVIDIA image" in ANATOMY.photo.credit


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.label


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    region = data["regions"][0]
    assert {"smSlices", "memorySlices", "l2Eighths"} <= set(region)
