"""DCI-204: which limit binds, and by how much. The tables are pinned here.

The coolant column differs from the spec's: the spec was worked with cp 3800
J/(kg·K) and 1.02 kg/L, and the engine has since read both from the shared
table (DCI-125: 3903 and 1.01956), which lifts the flow's capacity from
93,024 W to 95,504 W.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.engine import DESIGN_FLOW_LPM, cores_supported, simulate, usable_shelf_watts
from app.main import app
from app.margins import (
    REAR_DOOR_WATTS,
    limit_rows,
    shelf_loss_rows,
    socket_sweep,
)
from twinkit.testing import assert_engine_is_pure
from app import margins


def _row(response, row_id):
    return next(r for r in response.rows if r.id == row_id)


def test_the_module_is_pure():
    assert_engine_is_pure(margins)


def test_at_the_twins_settings_slots_bind_and_cores_supported_is_unchanged():
    m = limit_rows()
    assert m.binding == "slots"
    assert m.cores_supported == simulate()[-1].cores_supported == 36_864
    assert m.cores_supported == cores_supported(72, usable_shelf_watts(5), DESIGN_FLOW_LPM)
    power, coolant, air = _row(m, "power"), _row(m, "coolant"), _row(m, "air")
    assert (power.nodes, power.margin_percent, power.capacity_watts) == (88, 22.2, 132_000)
    assert (coolant.nodes, coolant.margin_percent, coolant.capacity_watts) == (86, 20.6, 95_504)
    assert (coolant.binds_above_socket_watts, coolant.binds_below_flow_lpm) == (663.2, 99.5)
    assert power.binds_above_socket_watts == 716.7
    assert m.coolant_rise_c == 10.0 and m.max_coolant_rise_c == 12.0
    assert (air.demand_watts, air.capacity_watts, air.counted, air.binding) == (
        28_800, REAR_DOOR_WATTS, False, False)
    assert air.source and air.source.url.startswith("https://")


def test_the_socket_sweep_table():
    got = [
        (m.socket_watts, _row(m, "coolant").nodes, _row(m, "coolant").margin_percent,
         _row(m, "power").nodes, _row(m, "power").margin_percent,
         _row(m, "coolant").binds_below_flow_lpm, m.binding, m.cores_supported)
        for m in socket_sweep()
    ]
    assert got == [
        (550, 86, 20.6, 88, 22.2, 99.5, "slots", 36_864),
        (600, 79, 10.5, 82, 14.6, 108.6, "slots", 36_864),
        (650, 73, 2.0, 77, 7.8, 117.6, "slots", 36_864),
        (700, 68, -5.3, 73, 1.9, 126.7, "coolant", 34_816),
    ]


def test_coolant_binds_above_663_watts_and_below_100_litres():
    assert limit_rows(socket_w=663).binding == "slots"
    assert limit_rows(socket_w=664).binding == "coolant"
    at99, at100 = limit_rows(flow_lpm=99), limit_rows(flow_lpm=100)
    assert at99.binding == "coolant" and at99.cores_supported == 36_352
    assert at100.binding == "slots" and at100.cores_supported == 36_864


def test_the_shelf_loss_rows():
    assert [(r.shelves_on, r.nodes_reserve_held, r.cores_reserve_held,
             r.nodes_reserve_spent, r.cores_reserve_spent) for r in shelf_loss_rows()] == [
        (5, 72, 36_864, 72, 36_864),
        (4, 66, 33_792, 72, 36_864),
        (3, 44, 22_528, 66, 33_792),
    ]
    assert 36_864 - 33_792 == 3_072


def test_the_endpoints():
    client = TestClient(app)
    page = client.get("/api/margins").json()
    assert page["current"]["binding"] == "slots"
    assert [s["socketWatts"] for s in page["socketSweep"]] == [550, 600, 650, 700]
    assert page["current"]["rows"][2]["bindsBelowFlowLpm"] == 99.5
    assert client.get("/api/margins?level=1").json()["notes"] != page["notes"]
    moved = client.post("/api/margins", json={"socketWatts": 700, "flowLpm": 120}).json()
    assert moved["binding"] == "coolant" and moved["coresSupported"] == 34_816
    assert client.post("/api/margins", json={"socketWatts": 900}).status_code == 422


def test_the_narration_quotes_the_coolant_nodes_the_engine_computes():
    from app.tour import TOUR_RESPONSE

    nodes = _row(limit_rows(), "coolant").nodes
    texts = [s.description for s in simulate()] + [s.script for s in TOUR_RESPONSE.tour.steps]
    assert any(f"the coolant allows {nodes}" in t for t in texts)
    assert not any("coolant allows 84" in t for t in texts)
