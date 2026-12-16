"""The upgrade planner: every start and target, and the route over it."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import (
    MAX_CAPACITY_GB,
    RDIMMS,
    SLOTS_TOTAL,
    UPGRADE_COUNTS,
    evaluate,
    slots_for,
    upgrades,
)
from app.main import app

STARTS = [(c, gb) for c in UPGRADE_COUNTS for gb in RDIMMS]
client = TestClient(app)


def by_id(options):
    return {o.id: o for o in options}


def test_from_768_gb_to_a_terabyte():
    options = by_id(upgrades(12, 64, 1024))
    add = options["16x64"]
    assert (add.capacity_gb, add.kept, add.bought, add.pulled) == (1024, 12, 4, 0)
    assert add.bandwidth_gbps == 256.0
    # A9 to A12 are not in the sixteen-slot layout, so four modules move.
    assert add.moved == 4 and add.moved_slots == [13, 14, 15, 16]
    swap = options["12x96"]
    assert (swap.capacity_gb, swap.kept, swap.bought, swap.pulled) == (1152, 0, 12, 12)
    assert swap.bandwidth_gbps == 499.2 and swap.needs_hpr_fans


@pytest.mark.parametrize(
    "added, capacity, bandwidth", [(4, 1024, 256.0), (8, 1280, 320.0), (12, 1536, 384.0)]
)
def test_adding_modules_to_768_gb(added, capacity, bandwidth):
    o = by_id(upgrades(12, 64))[f"{12 + added}x64"]
    assert (o.capacity_gb, o.bandwidth_gbps, o.bought) == (capacity, bandwidth, added)


@pytest.mark.parametrize("count, gb", STARTS)
def test_every_row_is_dell_allowed_and_adds_up(count, gb):
    old = set(slots_for(count))
    options = upgrades(count, gb)
    assert len(options) == len(UPGRADE_COUNTS) * len(RDIMMS)
    for o in options:
        pop = evaluate(slots_for(o.count), o.dimm_gb)
        assert pop.dell_allowed and pop.balanced
        assert (o.capacity_gb, o.bandwidth_gbps) == (pop.capacity_gb, pop.bandwidth_gbps)
        assert o.kept + o.bought == o.count and o.kept + o.pulled == count
        if o.dimm_gb != gb:
            assert o.kept == 0 and o.moved == 0 and not o.kept_slots
        # The three slot lists are the new layout, once each.
        slots = o.kept_slots + o.moved_slots + o.new_slots
        assert sorted(slots) == sorted(pop.slots) and len(slots) <= SLOTS_TOTAL
        assert len(o.kept_slots) + len(o.moved_slots) == o.kept
        assert len(o.new_slots) == o.bought and len(o.moved_slots) == o.moved
        assert set(o.kept_slots) <= old and not set(o.moved_slots) & old


@pytest.mark.parametrize("target", [1, 1024, 1536, 3073, MAX_CAPACITY_GB])
def test_a_target_filters_the_full_list_without_reordering(target):
    """The frontend relies on this: it asks once and filters by the slider."""
    full = upgrades(12, 64)
    assert upgrades(12, 64, target) == [o for o in full if o.capacity_gb >= target]


def test_sorted_by_bandwidth_then_fewest_bought():
    keys = [(-o.bandwidth_gbps, o.bought) for o in upgrades(12, 64, 1024)]
    assert keys == sorted(keys)


def test_above_the_maximum_is_an_empty_list_with_a_sentence():
    assert upgrades(12, 64, MAX_CAPACITY_GB + 1) == []
    body = client.get("/api/upgrades?count=12&dimm=64&target=6145").json()
    assert body["options"] == []
    assert "6,144 GB" in body["sentence"]


def test_the_route():
    body = client.get("/api/upgrades?count=12&dimm=64&target=1024").json()
    assert body["start"]["capacityGb"] == 768
    assert body["sentence"] == ""
    assert all(o["capacityGb"] >= 1024 for o in body["options"])


@pytest.mark.parametrize("query", ["count=13&dimm=64", "count=12&dimm=48", "count=0&dimm=64", "count=3&dimm=64"])
def test_unknown_starting_builds_are_404(query):
    assert client.get(f"/api/upgrades?{query}&target=1024").status_code == 404


def test_the_static_snapshots_cover_every_start():
    import json
    from pathlib import Path

    cfg = json.loads((Path(__file__).parents[2] / "frontend" / "static.json").read_text())
    assert cfg["params"]["count"] == [str(c) for c in UPGRADE_COUNTS]
    assert cfg["params"]["dimm"] == [str(g) for g in RDIMMS]
