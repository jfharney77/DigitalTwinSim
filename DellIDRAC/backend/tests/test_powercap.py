"""TI-050: a power cap is a request with a floor."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import powercap as pc
from app.catalog import CATALOG
from app.main import app
from app.models import PowerCapRequest
from twinkit.testing import assert_engine_is_pure

CAPS = range(100, 801, 10)
LOADS = range(0, 101, 5)


def test_the_model_is_pure():
    assert_engine_is_pure(pc)


def test_the_specs_worked_example():
    r = pc.powercap(PowerCapRequest(cap=300, load=100, servers=20, circuit_w=6600))
    assert (pc.FIXED_W, pc.CPU_FLOOR_W, r.server.floor_w) == (220, 130, 350)
    assert r.rack.budget_w == 6000
    assert r.rack.delivered_w == 7000
    assert not r.server.cap_met
    assert r.rack.budget_below_floor
    assert r.rack.budget_fits_circuit and not r.rack.draw_fits_circuit
    assert (r.rack.servers_by_cap, r.rack.servers_by_draw) == (22, 18)


@pytest.mark.parametrize("load", LOADS)
def test_delivered_stays_between_floor_and_demand(load):
    for cap in CAPS:
        d = pc.delivered_w(cap, load)
        assert pc.floor_w(load) <= d <= pc.demand_w(load)
        for point in pc.timeline(cap, load)[pc.STEP_AT_S:]:
            assert pc.floor_w(load) <= point.watts <= pc.demand_w(load)


@pytest.mark.parametrize("load", LOADS)
def test_cap_met_is_false_exactly_when_the_cap_is_under_the_floor(load):
    for cap in CAPS:
        assert pc.server(cap, load).cap_met == (cap >= pc.floor_w(load))


@pytest.mark.parametrize("load", LOADS)
def test_lowering_the_cap_never_raises_performance(load):
    perf = [pc.performance_pct(cap, load) for cap in CAPS]
    assert perf == sorted(perf)
    assert perf[-1] == 100.0


def test_rack_totals_are_sums_of_the_servers():
    for cap in (200, 300, 400, 700):
        for n in (1, 7, 40):
            one = pc.server(cap, 100)
            rack = pc.rack(one, cap, n, 6600)
            assert rack.delivered_w == sum([one.delivered_w] * n)
            assert rack.budget_w == sum([cap] * n)
            assert rack.floor_sum_w == sum([one.floor_w] * n)


def test_the_parts_add_up_to_the_draw():
    for cap in CAPS:
        for load in LOADS:
            one = pc.server(cap, load)
            assert sum(p.watts for p in one.parts) == one.delivered_w
            assert all(p.watts >= 0 for p in one.parts)


def test_the_timeline_overshoots_then_settles_on_the_cap():
    watts = [p.watts for p in pc.timeline(400, 100)]
    assert watts[pc.STEP_AT_S] == pc.demand_w(100) > 400
    assert watts[-1] == 400
    assert watts[pc.STEP_AT_S:] == sorted(watts[pc.STEP_AT_S:], reverse=True)


def test_get_and_post_agree_and_level_changes_only_prose():
    client = TestClient(app)
    got = client.get("/api/powercap?cap=300&load=100&servers=20&circuitW=6600&level=3")
    body = {"cap": 300, "load": 100, "servers": 20, "circuitW": 6600, "level": 3}
    assert got.status_code == 200
    assert got.json() == client.post("/api/powercap", json=body).json()
    novice = client.post("/api/powercap", json={**body, "level": 1}).json()
    for key in ("server", "rack", "timeline"):
        assert novice[key] == got.json()[key]
    assert novice["verdict"] != got.json()["verdict"]
    assert client.get("/api/powercap?cap=50").status_code == 422


def test_the_catalog_lists_the_capability_with_its_licence():
    category = next(c for c in CATALOG if c.id == "power")
    assert [o.id for o in category.options] == ["pwr-cap"]
    assert "Enterprise or Datacenter" in category.limits
