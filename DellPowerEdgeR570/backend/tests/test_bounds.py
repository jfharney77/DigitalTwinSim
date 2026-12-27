"""The lower bound on the server count, and the gap to first fit (DCI-274).

DCI-365 already checks first fit against an exact search in the tests. This
file checks the two bounds the app serves: neither may exceed the true
minimum, the larger equals first fit on all 36 shipped packings, the
inference fleet on 800 W is settled by the big-item bound on watts, and a
fleet on which first fit wastes a server shows a positive gap."""

from __future__ import annotations

import random

from fastapi.testclient import TestClient

from app import bounds as bounds_module
from app.bounds import BOUND_ROWS, big_item_bound, bound_row, lower_bound
from app.engine import expand, packed_placement, volume_bound, watt_limit
from app.main import app as api
from app.models import Fleet, WorkloadGroup
from app.presets import DEFAULT_SCENARIO, FLEETS, POWER, PROCESSORS, SCENARIOS, scenario_id
from twinkit.testing import assert_engine_is_pure

from .exact_packing import TooLarge
from .test_packing_optimal import PACKED, _capacity, _exact, _items, _ten_core_scenario

client = TestClient(api)


def _big_by_hand(scenario) -> int:
    """Workloads over half a server in one resource, from plain tuples."""
    cap, items = _capacity(scenario), _items(scenario)
    return max(sum(1 for d in items if 2 * d[r] > cap[r]) for r in range(4))


def test_the_module_is_pure():
    assert_engine_is_pure(bounds_module)


def test_both_bounds_stay_at_or_under_the_true_minimum():
    for sid in PACKED:
        s = SCENARIOS[sid]
        b = lower_bound(s)
        exact = _exact(s)
        assert b.volume_servers == volume_bound(s)[0]
        assert b.big_item_servers == big_item_bound(s)[0] == _big_by_hand(s)
        assert b.servers == max(b.volume_servers, b.big_item_servers)
        assert b.volume_servers <= exact and b.big_item_servers <= exact, sid


def test_first_fit_equals_the_bound_on_all_thirty_six():
    rows = {r.scenario_id: r for r in BOUND_ROWS}
    assert len(rows) == 72 == len(SCENARIOS)
    for sid in PACKED:
        r = rows[sid]
        assert r.packed_servers == len(packed_placement(SCENARIOS[sid]))
        assert r.servers_above_bound == 0 and r.proved_fewest, sid
        spare = rows[sid + "--spare"]
        assert (spare.packed_servers, spare.bound_servers, spare.sentence) == (
            r.packed_servers, r.bound_servers, r.sentence)


def test_the_volume_bound_is_tight_in_twenty_eight_and_big_item_settles_eight():
    kinds = {sid: lower_bound(SCENARIOS[sid]).kind for sid in PACKED}
    assert sum(k == "volume" for k in kinds.values()) == 28
    assert {sid for sid, k in kinds.items() if k == "big-item"} == {
        scenario_id("inference", p, w)
        for p in PROCESSORS for w in ("single-800", "redundant-800")
    }


def test_the_spec_table():
    def row(fleet, processor, power):
        r = bound_row(SCENARIOS[scenario_id(fleet, processor, power)])
        return r.packed_servers, r.volume_servers, r.big_item_servers

    for power in ("single-800", "redundant-800"):
        assert [row("memory-heavy", p, power)[:2] for p in PROCESSORS] == [
            (4, 4), (4, 4), (3, 3), (4, 4)]
        assert [row("core-heavy", p, power)[:2] for p in PROCESSORS] == [
            (2, 2), (3, 3), (4, 4), (5, 5)]
        assert [row("inference", p, power) for p in PROCESSORS] == [(6, 4, 6)] * 4
    # The spec shows a dash for the big-item bound outside the inference
    # fleet on 800 W: no shipped workload elsewhere is over half a server.
    for sid in PACKED:
        if lower_bound(SCENARIOS[sid]).kind == "volume":
            assert big_item_bound(SCENARIOS[sid]) == (0, None), sid
    for p in PROCESSORS:
        assert row("inference", p, "redundant-1500") == (2, 2, 0)


def test_inference_on_800_watts_is_named_as_the_watts_big_item_bound():
    s = SCENARIOS[scenario_id("inference", "e-core-144", "single-800")]
    b = lower_bound(s)
    assert (b.kind, b.resource, b.servers) == ("big-item", "power", 6)
    assert (b.volume_servers, b.volume_resource) == (4, "power")
    budget = watt_limit(s) - s.base_watts
    watts = sorted(w.watts for w in expand(s))
    assert budget == 650 and sum(watts) == 6 * 380 + 3 * 15 == 2325
    assert sum(1 for w in watts if 2 * w > budget) == 6
    # On the 1,500 W build the budget is 1,350 W and a service is under half.
    big = SCENARIOS[scenario_id("inference", "e-core-144", "redundant-1500")]
    assert watt_limit(big) - big.base_watts == 1350 and 2 * 380 <= 1350
    assert lower_bound(big)[:3] == (2, "volume", "accelerators")


def test_exactly_half_a_server_is_not_a_big_item():
    fleet = Fleet(id="half", name="half", summary="test only", groups=[
        WorkloadGroup(kind="h", label="half", count=4, vcpus=72, memory_gb=1,
                      accelerators=0, watts=1)])
    s = DEFAULT_SCENARIO.model_copy(update={"id": "half", "fleet": fleet})
    assert big_item_bound(s) == (0, None)       # 72 is exactly half of 144
    assert bound_row(s).packed_servers == 2 == lower_bound(s).servers


def test_a_fleet_first_fit_wastes_a_server_on_shows_a_positive_gap():
    s = _ten_core_scenario()                    # 6, 6, 5, 4, 3, 2, 2, 2 on 10
    r = bound_row(s)
    assert (r.packed_servers, r.volume_servers, r.big_item_servers) == (4, 3, 2)
    assert r.servers_above_bound == 1 and not r.proved_fewest
    assert _exact(s) == 3                       # here the gap is first fit's
    assert "not proved" in r.sentence.lower()


def test_the_gap_is_never_negative_on_random_fleets():
    rng = random.Random(274)
    tight = 0
    for _ in range(150):
        fleet = Fleet(id="r", name="r", summary="r", groups=[
            WorkloadGroup(kind=f"g{i}", label=f"g{i}", count=rng.randint(1, 4),
                          vcpus=rng.choice([4, 8, 16, 32, 64, 80]),
                          memory_gb=rng.choice([16, 64, 256, 600]),
                          accelerators=rng.choice([0, 0, 1, 2]),
                          watts=rng.choice([15, 90, 380]))
            for i in range(rng.randint(1, 3))])
        s = SCENARIOS[rng.choice(PACKED)].model_copy(update={"id": "r", "fleet": fleet})
        r = bound_row(s)
        assert r.servers_above_bound >= 0
        try:
            exact = _exact(s)
        except TooLarge:
            continue
        assert r.bound_servers <= exact <= r.packed_servers
        tight += r.bound_servers == exact
    assert tight >= 50


def test_the_route_serves_every_scenario_at_every_level():
    listed = [s["id"] for s in client.get("/api/scenarios").json()]
    by_level = {}
    for level in range(1, 6):
        body = client.get(f"/api/bounds?level={level}").json()
        assert [r["scenarioId"] for r in body["rows"]] == listed
        assert all(r["serversAboveBound"] == 0 and r["provedFewest"] for r in body["rows"])
        by_level[level] = body
    assert client.get("/api/bounds").json() == by_level[3]
    for i in range(72):
        texts = [by_level[l]["rows"][i]["sentence"] for l in range(1, 6)]
        assert len(set(texts)) == 5
        assert len(texts[0]) > len(texts[4])
    row = next(r for r in by_level[3]["rows"]
               if r["scenarioId"] == "inference--e-core-144--single-800")
    assert row["boundKind"] == "big-item" and row["boundResource"] == "power"
    assert row["sentence"].startswith("6 servers is the fewest")
    assert "380 W" in row["sentence"] and "650 W" in row["sentence"]


def test_the_pack_answer_did_not_gain_the_bound():
    body = client.get("/api/pack").json()
    assert "bound" not in body and "serversAboveBound" not in body["outcome"]
