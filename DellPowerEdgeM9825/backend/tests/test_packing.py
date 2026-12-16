"""TI-078: what a partly used rack draws under three placements."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import packing as module
from app.engine import simulate
from app.main import app
from app.packing import packing, restore_minutes
from twinkit.testing import assert_engine_is_pure


def _rows(busy):
    return {r.id: r for r in packing(busy).rows}


def test_the_module_is_pure():
    assert_engine_is_pure(module)


def test_a_booted_idle_rack_draws_nearly_half_of_full_load():
    p = packing(0.5)
    assert (p.idle_watts, p.full_watts, p.idle_percent) == (51_120, 108_000, 47.3)


def test_half_busy_only_powering_off_saves():
    rows = _rows(0.5)
    assert [rows[i].it_watts for i in ("spread", "packed-idle", "packed-off")] == [
        79_560, 79_560, 55_080]
    assert packing(0.5).saving_watts == 24_480
    off = rows["packed-off"]
    assert (off.nodes_on, off.nodes_off, off.cores_ready) == (36, 36, 18_432)
    assert off.restore_minutes == restore_minutes() == 15
    assert rows["packed-idle"].cores_ready == 36_864
    assert rows["packed-idle"].restore_minutes == 0


def test_the_ledger_closes_and_packing_alone_moves_nothing_at_any_share():
    for percent in range(101):
        rows = _rows(percent / 100)
        for r in rows.values():
            assert r.liquid_watts + r.air_watts == r.it_watts
        assert rows["spread"].it_watts == rows["packed-idle"].it_watts, percent
        assert rows["spread"].liquid_watts == rows["packed-idle"].liquid_watts, percent
        assert rows["packed-off"].it_watts <= rows["packed-idle"].it_watts


def test_a_share_that_is_not_a_whole_node_leaves_one_node_partly_busy():
    # 0.51 of 72 is 36.72 nodes: 37 awake, and the same work as spreading it.
    off = _rows(0.51)["packed-off"]
    assert off.nodes_on == 37


def test_the_ends_are_the_trace_s_own_steps():
    trace = {s.phase: s for s in simulate()}
    full = trace["load"]
    for r in _rows(1.0).values():
        assert (r.it_watts, r.liquid_watts, r.air_watts, r.coolant_rise_c) == (
            full.it_watts, full.liquid_watts, full.air_watts, full.coolant_rise_c)
        assert (r.nodes_off, r.restore_minutes) == (0, 0)
    # Nothing to do: idle is the step with the links up, all off is the step
    # where the shelves are on and no sled has been released.
    none = _rows(0.0)
    assert none["packed-idle"].it_watts == trace["fabric"].it_watts
    assert none["packed-off"].it_watts == trace["power"].it_watts
    assert none["packed-off"].cores_ready == 0


def test_the_routes():
    client = TestClient(app)
    page = client.get("/api/packing?busy=0.5").json()
    assert page["current"]["savingWatts"] == 24_480 and len(page["notes"]) == 3
    assert client.post("/api/packing", json={"busy": 0.5}).json() == page["current"]
    assert client.get("/api/packing?busy=1.2").status_code == 422
    assert client.get("/api/packing?level=1").json()["notes"] != page["notes"]
