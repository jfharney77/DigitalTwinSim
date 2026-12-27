"""Geometry and data invariants for every build's floorplan."""

from typing import get_args

import pytest

from app.anatomy import anatomy_for, front_card_regions, rear_card_regions
from app.builds import BUILDS
from app.leveling import leveled
from app.models import RegionKind

MAPS = list(BUILDS)


@pytest.mark.parametrize("build_id", MAPS)
def test_region_ids_unique_in_bounds_and_apart(build_id):
    a = anatomy_for(build_id)
    ids = [r.id for r in a.regions]
    assert len(ids) == len(set(ids))
    for r in a.regions:
        assert r.w > 0 and r.h > 0 and r.description.strip(), r.id
        assert 0 <= r.x and r.x + r.w <= a.width, r.id
        assert 0 <= r.y and r.y + r.h <= a.height, r.id
    for i, p in enumerate(a.regions):
        for q in a.regions[i + 1:]:
            assert (p.x + p.w <= q.x or q.x + q.w <= p.x or p.y + p.h <= q.y or q.y + q.h <= p.y), (
                f"{p.id} overlaps {q.id}")


@pytest.mark.parametrize("build_id", MAPS)
def test_every_front_card_is_upstream_of_every_fan_processor_and_dimm(build_id):
    """Front is x=0 and air runs toward +x: the geometry itself has to say
    that the cards breathe first."""
    regions = {r.id: r for r in anatomy_for(build_id).regions}
    cards = [regions[i] for i in front_card_regions(BUILDS[build_id])]
    assert cards
    behind = [r for r in regions.values() if r.kind in {"cooling", "cpu", "memory"}]
    assert max(c.x + c.w for c in cards) <= min(r.x for r in behind)


@pytest.mark.parametrize("build_id", MAPS)
def test_the_map_has_the_configurations_slots(build_id):
    build = BUILDS[build_id]
    ids = {r.id for r in anatomy_for(build_id).regions}
    front = 4 if build.config == "dw" else 8
    rear = len(rear_card_regions(build))
    assert len([i for i in ids if i.startswith("gpu-")]) == front + rear
    assert set(front_card_regions(build)) | set(rear_card_regions(build)) <= ids
    assert ("r1v" in ids) == (rear == 0)


def test_six_fans_and_every_kind_drawn():
    a = anatomy_for()
    assert len([r for r in a.regions if r.kind == "cooling"]) == 6
    assert {r.kind for r in a.regions} == set(get_args(RegionKind))


def test_stats_sources_and_overview():
    a = anatomy_for()
    assert a.stats and a.sources and a.overview.strip()


def test_camel_case_wire_format():
    data = anatomy_for().model_dump(by_alias=True)
    assert "formFactor" in data and "description" in data["regions"][0]


@pytest.mark.parametrize("build_id", MAPS)
def test_every_block_is_readable_at_level_one(build_id):
    plain = anatomy_for(build_id)
    for region, novice in zip(plain.regions, leveled(plain, 1).regions):
        assert region.description != novice.description, region.id


@pytest.mark.parametrize("build_id", MAPS)
def test_every_region_has_depth_for_the_isometric_view(build_id):
    regions = anatomy_for(build_id).regions
    assert all(r.z is not None and r.height and r.height > 0 for r in regions)
    assert len({r.z for r in regions}) >= 2
