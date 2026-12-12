"""Geometry and data invariants of the three-ceilings map."""

from typing import get_args

import pytest

from app.anatomy import ANATOMY
from app.engine import CARD_HEIGHT_MM, CHASSIS_WIDTH_MM, simulate
from app.models import RegionKind

BOXES = {r.id: r for r in ANATOMY.regions}


def test_ids_unique_and_inside_the_map():
    assert len(BOXES) == len(ANATOMY.regions)
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0 and r.description.strip(), r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            assert (a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y), (a.id, b.id)


def test_every_kind_is_drawn():
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_three_rails_two_coolers_one_card_slot():
    assert sum(r.kind == "rail" for r in ANATOMY.regions) == 3
    assert BOXES["cooler-65"].w * BOXES["cooler-65"].h < BOXES["cooler-125"].w * BOXES["cooler-125"].h
    gpu, slot = BOXES["gpu"], BOXES["pcie-slot"]
    assert gpu.y + gpu.h <= slot.y and (gpu.x, gpu.w) == (slot.x, slot.w)


def test_the_end_view_is_to_scale():
    ratio = BOXES["card-height"].w / BOXES["chassis-width"].w
    assert ratio == pytest.approx(CARD_HEIGHT_MM / CHASSIS_WIDTH_MM, rel=0.01)


def test_stats_and_sources():
    assert ANATOMY.stats and ANATOMY.sources and ANATOMY.overview.strip()
    assert ANATOMY.photo is None


def test_flow_paths_follow_the_trace():
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert flow_path_problems(ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace) == []


def test_no_flow_line_runs_through_the_middle_of_a_labelled_block():
    for path in ANATOMY.flow_paths:
        for (x1, y1), (x2, y2) in zip(path.points, path.points[1:]):
            for r in ANATOMY.regions:
                cx, cy = r.x + r.w / 2, r.y + r.h / 2
                if x1 == x2:
                    crosses = r.x < x1 < r.x + r.w and min(y1, y2) < r.y + r.h and max(y1, y2) > r.y
                    off = abs(x1 - cx)
                else:
                    assert y1 == y2
                    crosses = r.y < y1 < r.y + r.h and min(x1, x2) < r.x + r.w and max(x1, x2) > r.x
                    off = abs(y1 - cy)
                if crosses:
                    assert off >= 1.5, (path.id, r.id, off)
