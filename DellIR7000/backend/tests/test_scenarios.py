"""The branch-leak failure trace (TI-043): the balance with its third term,
both orders of response, and the healthy trace left alone."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import TraceProfile, assert_engine_is_pure, assert_trace_invariants
from twinkit.viz import assert_viz

import app.scenarios as sc
from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app as api
from app.models import ThermalState

client = TestClient(api)
OTHER_BAYS = [i for i in range(4) if i != sc.LEAK_BAY_INDEX]
PROFILE = TraceProfile(phases=["steady", "leak", "respond", "isolate", "degraded"], anatomy=ANATOMY)


@pytest.mark.parametrize("order", sc.ORDERS)
def test_trace_invariants(order):
    trace = sc.branch_leak(order)
    assert_trace_invariants(trace, PROFILE)
    assert trace == sc.branch_leak(order)


def test_scenarios_module_is_pure():
    assert_engine_is_pure(sc)


@pytest.mark.parametrize("order", sc.ORDERS)
def test_books_balance_with_stored_heat_in_integers(order):
    for s in sc.branch_leak(order):
        for v in (s.liquid_watts, s.air_watts, s.stored_watts, s.it_load_watts):
            assert isinstance(v, int)
        assert s.liquid_watts + s.air_watts + s.stored_watts == s.it_load_watts, s.step
        assert sum(s.bay_load_watts) == s.it_load_watts
        assert sum(s.bay_flow_lpm) == pytest.approx(s.flow_lpm, abs=0.5)


def test_power_first_never_exceeds_the_steady_plate_temperature():
    assert all(s.bay_plate_c <= sc.PLATE_STEADY_C for s in sc.branch_leak(sc.POWER_FIRST))


def test_valve_first_trips_after_margin_times_capacity_over_power():
    trace = sc.branch_leak(sc.VALVE_FIRST)
    respond, trip = trace[2], trace[3]
    want = sc.PLATE_MARGIN_K * sc.PLATE_CAPACITY_J_PER_K / respond.stored_watts
    assert respond.trip_seconds == round(want, 1) == 10.8
    assert trip.elapsed_seconds - respond.elapsed_seconds == round(want) == 11
    assert trip.bay_plate_c == sc.PLATE_STEADY_C + sc.PLATE_MARGIN_K == 80


@pytest.mark.parametrize("order", sc.ORDERS)
def test_the_other_three_bays_never_change(order):
    trace = sc.branch_leak(order)
    for s in trace:
        for i in OTHER_BAYS:
            assert s.bay_load_watts[i] == trace[0].bay_load_watts[i] == 66_000
            assert s.bay_flow_lpm[i] == trace[0].bay_flow_lpm[i]


def test_load_without_flow_only_in_the_valve_first_transient():
    for order in sc.ORDERS:
        dry = [
            (order, s.phase)
            for s in sc.branch_leak(order)
            if any(load and not flow for load, flow in zip(s.bay_load_watts, s.bay_flow_lpm))
        ]
        assert dry == ([(sc.VALVE_FIRST, "respond")] if order == sc.VALVE_FIRST else [])


@pytest.mark.parametrize("order", sc.ORDERS)
def test_after_isolation_flow_falls_with_the_load(order):
    first, last = sc.branch_leak(order)[0], sc.branch_leak(order)[-1]
    assert (last.it_load_watts, last.flow_lpm) == (198_000, 296)
    assert last.flow_lpm / first.flow_lpm == pytest.approx(
        last.it_load_watts / first.it_load_watts, abs=0.002
    )


def test_each_order_has_its_price():
    power, valve = sc.branch_leak(sc.POWER_FIRST), sc.branch_leak(sc.VALVE_FIRST)
    assert power[-1].coolant_lost_l == 0.79 > valve[-1].coolant_lost_l == 0.54
    assert power[-1].bay_plate_c == 40.1 < valve[-1].bay_plate_c


def test_first_step_is_the_healthy_steady_state():
    healthy, first = simulate()[-1], sc.branch_leak()[0]
    for name in ThermalState.model_fields:
        if name not in ("step", "label", "description", "cycle_cost"):
            assert getattr(first, name) == getattr(healthy, name), name


def test_routes():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == [sc.HEALTHY, sc.LEAK]
    plain = client.get("/api/thermal")
    assert plain.content == client.get("/api/thermal?scenario=healthy").content
    assert "storedWatts" not in plain.json()["trace"][0]
    for order in sc.ORDERS:
        body = client.get(f"/api/thermal?scenario=branch-leak&order={order}").json()
        assert_viz(body)
        assert "bayPlateC" in body["trace"][0] and "coolantLostL" in body["trace"][0]
    assert client.get("/api/thermal?scenario=nope").status_code == 404
    assert client.get("/api/thermal?scenario=branch-leak&order=nope").status_code == 404
