"""First-fit decreasing against the true minimum (DCI-365).

The engine packs by first-fit decreasing, a heuristic that can open more
servers than a fleet needs. ``exact_packing.fewest_servers`` finds the real
minimum by a pattern search that shares no code with the engine. On every
scenario this twin ships the two agree, and these tests keep that true: a new
fleet on which first fit wastes a server fails here, by name.

The volume bound (the fleet's totals over one server's limits, rounded up) is
checked against the same minimum. It is tight everywhere except the inference
fleet on an 800 W supply, where one 380 W service fills a 650 W budget."""

from __future__ import annotations

import random

import pytest
from fastapi.testclient import TestClient

from app.engine import (
    core_limit,
    expand,
    memory_limit,
    outcome,
    packed_placement,
    volume_bound,
    watt_limit,
)
from app.main import app as api
from app.models import Fleet, Processor, WorkloadGroup
from app.presets import DEFAULT_SCENARIO, FLEETS, POWER, PROCESSORS, SCENARIOS, scenario_id

from .exact_packing import TooLarge, brute_force, fewest_servers, patterns

#: The 36 packings: the "--spare" ids pack identically and add an empty server.
PACKED = [sid for sid in SCENARIOS if not sid.endswith("--spare")]


def _capacity(scenario) -> tuple[int, int, int, int]:
    """What one empty server offers, read from the scenario's own fields."""
    return (
        core_limit(scenario),
        memory_limit(scenario),
        scenario.accelerator_slots,
        watt_limit(scenario) - scenario.base_watts,
    )


def _items(scenario) -> list[tuple[int, int, int, int]]:
    cap = _capacity(scenario)
    every = [(w.vcpus, w.memory_gb, w.accelerators, w.watts) for w in expand(scenario)]
    return [d for d in every if all(x <= c for x, c in zip(d, cap))]


def _exact(scenario) -> int:
    counts: dict[tuple[int, ...], int] = {}
    for d in _items(scenario):
        counts[d] = counts.get(d, 0) + 1
    return fewest_servers(_capacity(scenario), list(counts.items()))


def _bound_by_hand(scenario) -> int:
    """The volume bound from the scenario's fields, without the engine's
    function: ceil(total / one server's limit), the largest over resources."""
    cap, items = _capacity(scenario), _items(scenario)
    return max(
        (-(-sum(d[r] for d in items) // cap[r]) for r in range(4) if cap[r] > 0),
        default=0,
    )


def test_there_are_thirty_six_packings():
    assert len(PACKED) == 36 == len(FLEETS) * len(PROCESSORS) * len(POWER)


def test_first_fit_is_optimal_on_every_shipped_scenario():
    for sid in PACKED:
        scenario = SCENARIOS[sid]
        ffd = len(packed_placement(scenario))
        try:
            exact = _exact(scenario)
        except TooLarge as e:  # a future fleet with many workload types
            pytest.skip(f"{sid}: {e}; the exact search does not cover this fleet")
        assert ffd == exact, (
            f"{sid}: first fit opens {ffd} servers and {exact} would do. The "
            "twin's server count and its binding-constraint story are no longer "
            "the fleet's; change the packing or say so on the page."
        )
        assert outcome(scenario).server_count == exact, sid


def test_the_spare_scenarios_hold_the_same_packing_plus_at_most_one():
    for sid in PACKED:
        base, spare = SCENARIOS[sid], SCENARIOS[sid + "--spare"]
        assert packed_placement(base) == packed_placement(spare)
        extra = outcome(spare).server_count - _exact(base)
        assert extra in (0, 1), sid
        assert outcome(spare).volume_bound == outcome(base).volume_bound


def test_the_volume_bound_never_exceeds_the_optimum_and_where_they_differ():
    gaps = {}
    for sid in PACKED:
        scenario = SCENARIOS[sid]
        bound, by = volume_bound(scenario)
        assert bound == _bound_by_hand(scenario), sid
        exact = _exact(scenario)
        assert 0 < bound <= exact, sid
        assert by is not None
        if bound < exact:
            gaps[sid] = (exact, bound, by)
    # The one family where the totals understate the need: the inference fleet
    # on either 800 W build, on all four processors. 6 servers against 4.
    expected = {
        scenario_id("inference", p, w): (6, 4, "power")
        for p in PROCESSORS for w in ("single-800", "redundant-800")
    }
    assert gaps == expected


def test_the_pinned_counts():
    def row(fleet, processor, power):
        o = outcome(SCENARIOS[scenario_id(fleet, processor, power)])
        return o.server_count, o.volume_bound, o.volume_bound_by

    for power in POWER:
        assert row("memory-heavy", "e-core-144", power) == (4, 4, "memory")
        assert row("memory-heavy", "e-core-96", power) == (4, 4, "memory")
        assert row("memory-heavy", "p-core-86", power) == (3, 3, "cores")
        assert row("memory-heavy", "p-core-64", power) == (4, 4, "cores")
        assert [row("core-heavy", p, power) for p in PROCESSORS] == [
            (2, 2, "cores"), (3, 3, "cores"), (4, 4, "cores"), (5, 5, "cores"),
        ]
    for p in PROCESSORS:
        assert row("inference", p, "single-800") == (6, 4, "power")
        assert row("inference", p, "redundant-800") == (6, 4, "power")
        # Six cards over three positions is 2, and so is 2,325 W over 1,350 W.
        # Accelerator positions come first in the engine's order of resources.
        assert row("inference", p, "redundant-1500") == (2, 2, "accelerators")


def test_why_the_inference_fleet_needs_six_on_800_watts():
    scenario = SCENARIOS[scenario_id("inference", "e-core-144", "single-800")]
    budget = watt_limit(scenario) - scenario.base_watts
    watts = sum(w.watts for w in expand(scenario))
    assert budget == 650 and watts == 2325
    assert -(-watts // budget) == 4 and round(watts / budget, 2) == 3.58
    service = max(w.watts for w in expand(scenario))
    assert service == 380 and 2 * service > budget >= service
    # One service per server, and the three 15 W helpers ride along.
    held = [[w.kind for w in s] for s in packed_placement(scenario)]
    assert [h.count("infer") for h in held] == [1] * 6


# --- The oracle catches first fit wasting a server ----------------------------


def _ten_core_scenario():
    """Test-only: a server offering 10 vCPUs, memory and watts ample, and
    workloads asking 6, 6, 5, 4, 3, 2, 2 and 2 vCPUs."""
    sizes = [(6, 2), (5, 1), (4, 1), (3, 1), (2, 3)]
    fleet = Fleet(
        id="ffd-waste", name="ffd-waste", summary="test only",
        groups=[
            WorkloadGroup(kind=f"v{v}", label=f"{v} vCPUs", count=n, vcpus=v,
                          memory_gb=1, accelerators=0, watts=1)
            for v, n in sizes
        ],
    )
    processor = Processor(
        id="ten", name="test-only 10 cores", core_type="e-core", cores=10,
        threads=10, memory_ceiling_gb=1024, largest_dimm_gb=64,
    )
    return DEFAULT_SCENARIO.model_copy(update={
        "id": "ffd-waste", "fleet": fleet, "processor": processor,
    })


def test_the_oracle_catches_first_fit_wasting_a_server():
    scenario = _ten_core_scenario()
    placement = packed_placement(scenario)
    assert [[w.vcpus for w in s] for s in placement] == [[6, 4], [6, 3], [5, 2, 2], [2]]
    assert _exact(scenario) == 3
    assert brute_force(_capacity(scenario), _items(scenario)) == 3
    assert volume_bound(scenario) == (3, "cores")
    # 6+4, 6+2+2 and 5+3+2 hold it in three.
    assert all(sum(s) == 10 for s in ([6, 4], [6, 2, 2], [5, 3, 2]))
    with pytest.raises(AssertionError):
        assert len(placement) == _exact(scenario)


# --- The oracle itself ---------------------------------------------------------


def test_the_pattern_search_agrees_with_brute_force_on_small_fleets():
    rng = random.Random(365)
    wasted = 0
    for _ in range(300):
        cap = (rng.randint(6, 14), rng.randint(6, 14))
        items = [
            (rng.randint(1, cap[0]), rng.randint(1, cap[1]))
            for _ in range(rng.randint(1, 8))
        ]
        counts: dict[tuple[int, ...], int] = {}
        for d in items:
            counts[d] = counts.get(d, 0) + 1
        exact = fewest_servers(cap, list(counts.items()))
        assert exact == brute_force(cap, items)
        bound = max(-(-sum(d[r] for d in items) // cap[r]) for r in range(2))
        assert bound <= exact <= len(items)
        wasted += bound < exact
    assert wasted >= 30  # the generator reaches fleets the totals understate


def test_patterns_lists_every_way_to_fill_one_server():
    # 10 units; a 6 and a 4, two of each: 6, 4, 4+4, 6+4.
    found = patterns((10,), [(6,), (4,)], [2, 2])
    assert sorted(found) == [(0, 1), (0, 2), (1, 0), (1, 1)]


def test_a_fleet_too_large_for_the_search_says_so():
    many = [((i,), 3) for i in range(1, 60)]
    with pytest.raises(TooLarge):
        fewest_servers((400,), many)


def test_first_fit_never_beats_the_optimum_or_the_bound_on_random_fleets():
    rng = random.Random(570365)
    checked = 0
    for _ in range(120):
        fleet = Fleet(id="r", name="r", summary="r", groups=[
            WorkloadGroup(
                kind=f"g{i}", label=f"g{i}", count=rng.randint(1, 4),
                vcpus=rng.choice([4, 8, 16, 32, 64]),
                memory_gb=rng.choice([16, 64, 256, 512]),
                accelerators=rng.choice([0, 0, 1]),
                watts=rng.choice([15, 90, 380]),
            )
            for i in range(rng.randint(1, 3))
        ])
        scenario = DEFAULT_SCENARIO.model_copy(update={
            "id": "r", "fleet": fleet,
            "processor": rng.choice(list(PROCESSORS.values())),
            "power": rng.choice(list(POWER.values())),
        })
        ffd = len(packed_placement(scenario))
        exact = _exact(scenario)
        bound, _ = volume_bound(scenario)
        assert bound <= exact <= ffd
        checked += 1
    assert checked == 120


# --- Served ---------------------------------------------------------------------


def test_the_bound_is_served_beside_the_count():
    client = TestClient(api)
    sid = scenario_id("inference", "e-core-144", "single-800")
    body = client.get("/api/pack", params={"scenario": sid}).json()
    assert body["outcome"]["serverCount"] == 6
    assert body["outcome"]["volumeBound"] == 4
    assert body["outcome"]["volumeBoundBy"] == "power"
    assert [(r["serverCount"], r["volumeBound"]) for r in body["comparison"]] == [(6, 4)] * 4
    default = client.get("/api/pack").json()
    assert default["outcome"]["volumeBound"] == 4
    assert default["outcome"]["volumeBoundBy"] == "memory"
