"""Geometry and data invariants for the XE8640 floorplan."""

from typing import get_args

from twinkit.flow import flow_path_problems

from app.anatomy import ANATOMY
from app.engine import simulate
from app.models import HEAT_KINDS, RegionKind

BY_ID = {r.id: r for r in ANATOMY.regions}
GPUS = [f"gpu-g{i}" for i in range(1, 5)]


def test_region_ids_unique():
    assert len(BY_ID) == len(ANATOMY.regions)


def test_regions_within_bounds_and_positive():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            assert (a.x + a.w <= b.x or b.x + b.w <= a.x
                    or a.y + a.h <= b.y or b.y + b.h <= a.y), f"{a.id} overlaps {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_every_kind_is_used_and_every_inside_kind_makes_heat():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == set(get_args(RegionKind))
    assert kinds - HEAT_KINDS == {"radiator", "external"}


def test_four_identical_gpus_each_with_its_own_pump():
    first = BY_ID[GPUS[0]]
    for i, gid in enumerate(GPUS, start=1):
        gpu, pump = BY_ID[gid], BY_ID[f"pump-g{i}"]
        assert (gpu.w, gpu.h) == (first.w, first.h)
        assert pump.kind == "pump"
        assert gpu.x <= pump.x and pump.x + pump.w <= gpu.x + gpu.w, gid


def test_air_passes_radiator_then_fans_then_leaves_at_the_rear():
    """Front is left: the radiator stands in front of every heat source that
    is cooled by air alone."""
    radiator = BY_ID["radiator"]
    for rid in ["front-fans", "mid-fans", "host-cpus", *GPUS]:
        assert radiator.x + radiator.w <= BY_ID[rid].x, rid


def test_the_facility_pipe_is_outside_and_nothing_flows_to_it():
    pipe = BY_ID["facility-water"]
    assert pipe.kind == "external"
    inside_bottom = max(r.y + r.h for r in ANATOMY.regions if r is not pipe)
    assert pipe.y > inside_bottom
    for path in ANATOMY.flow_paths:
        for x, y in path.points:
            assert not (pipe.y <= y <= pipe.y + pipe.h and pipe.x <= x <= pipe.x + pipe.w)


def test_flow_paths_run_from_each_gpu_to_the_radiator():
    problems = flow_path_problems(ANATOMY.flow_paths, width=ANATOMY.width,
                                  height=ANATOMY.height, trace=simulate())
    assert not problems, problems
    radiator = BY_ID["radiator"]
    assert len(ANATOMY.flow_paths) == 4
    for i, path in enumerate(ANATOMY.flow_paths, start=1):
        x, y = path.points[0]
        gpu = BY_ID[f"gpu-g{i}"]
        assert gpu.x <= x <= gpu.x + gpu.w and gpu.y <= y <= gpu.y + gpu.h
        x, _ = path.points[-1]
        assert radiator.x <= x <= radiator.x + radiator.w


def test_no_photographs_are_claimed():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats and ANATOMY.sources and ANATOMY.overview.strip()


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data and "flowPaths" in data
