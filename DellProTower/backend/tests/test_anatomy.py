"""Geometry and data invariants of the Pro Tower's power map."""

from typing import get_args

import pytest

from app import budget as b
from app.anatomy import ANATOMY, HEIGHT_MM, WIDTH_MM
from app.engine import region_overrides, simulate
from app.models import RegionKind

BOXES = {r.id: r for r in ANATOMY.regions}


def _boxes(supply: str):
    """The map as the page draws it for one supply."""
    over = {o.id: o for o in region_overrides(b.DEFAULT_CPU, b.DEFAULT_CARD, supply)}
    return [
        r.model_copy(update={"w": over[r.id].w}) if r.id in over and over[r.id].w else r
        for r in ANATOMY.regions
    ]


@pytest.mark.parametrize("supply", list(b.SUPPLIES))
def test_ids_unique_and_inside_the_map(supply):
    assert len(BOXES) == len(ANATOMY.regions)
    for r in _boxes(supply):
        assert r.w > 0 and r.h > 0 and r.description.strip(), r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


@pytest.mark.parametrize("supply", list(b.SUPPLIES))
def test_regions_do_not_overlap(supply):
    rs = _boxes(supply)
    for i, a in enumerate(rs):
        for c in rs[i + 1:]:
            assert (a.x + a.w <= c.x or c.x + c.w <= a.x or a.y + a.h <= c.y or c.y + c.h <= a.y), (a.id, c.id)


def test_every_kind_is_drawn():
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_three_slots_in_order_with_the_card_over_the_x16():
    slots = [r for r in ANATOMY.regions if r.kind == "slot"]
    assert [s.id for s in slots] == ["pcie-x16", "pcie-x1-a", "pcie-x1-b"]
    assert slots[0].y < slots[1].y < slots[2].y
    assert slots[0].w > slots[1].w == slots[2].w
    gpu = BOXES["gpu"]
    assert gpu.y + gpu.h <= slots[0].y and (gpu.x, gpu.w) == (slots[0].x, slots[0].w)


def test_two_bays_one_m2_and_two_dimm_slots_are_named():
    assert {"hdd-bay", "odd-bay", "m2"} == {r.id for r in ANATOMY.regions if r.kind == "storage"}
    assert "× 2" in BOXES["ddr5"].label


def test_the_front_view_is_to_scale():
    front = BOXES["chassis-front"]
    assert front.h / front.w == pytest.approx(HEIGHT_MM / WIDTH_MM, rel=0.01)


def test_stats_and_sources():
    assert ANATOMY.stats and ANATOMY.sources and ANATOMY.overview.strip()
    assert ANATOMY.photo is None
    urls = [s.url for s in ANATOMY.sources]
    assert len(urls) == len(set(urls))


def test_flow_paths_follow_the_trace():
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert flow_path_problems(ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace) == []


@pytest.mark.parametrize("supply", list(b.SUPPLIES))
def test_no_flow_line_runs_through_the_middle_of_a_labelled_block(supply):
    for path in ANATOMY.flow_paths:
        for (x1, y1), (x2, y2) in zip(path.points, path.points[1:]):
            for r in _boxes(supply):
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
