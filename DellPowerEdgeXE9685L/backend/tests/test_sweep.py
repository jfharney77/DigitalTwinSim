"""DCI-209: the liquid share at every load. The straight-line table is pinned."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import sweep
from app.main import app
from app.sweep import load_at, point, share_rows
from app.engine import _LOADS, simulate
from twinkit.testing import assert_engine_is_pure

QUARTERS = (0.0, 0.25, 0.5, 0.75, 1.0)


def test_the_module_is_pure():
    assert_engine_is_pure(sweep)


def test_the_straight_line_table():
    got = [
        (p.utilisation, p.power_watts, p.liquid_watts, p.air_watts,
         p.liquid_share_percent, p.rack_air_kw, p.rack_liquid_kw)
        for p in share_rows(us=QUARTERS)
    ]
    assert got == [
        (0.0, 4_700, 2_900, 1_800, 61.7, 21.6, 34.8),
        (0.25, 6_770, 4_450, 2_320, 65.7, 27.8, 53.4),
        (0.5, 8_840, 6_000, 2_840, 67.9, 34.1, 72.0),
        (0.75, 10_910, 7_550, 3_360, 69.2, 40.3, 90.6),
        (1.0, 12_980, 9_100, 3_880, 70.1, 46.6, 109.2),
    ]
    assert point(0).coolant_rise_c == 2.2 and point(1).coolant_rise_c == 6.9


@pytest.mark.parametrize("model", sweep.MODELS)
def test_both_ends_are_the_traces_own_steps_and_the_heat_closes(model):
    trace = simulate()
    for u, step in ((0.0, 6), (1.0, 7)):
        assert load_at(u, model) == pytest.approx(_LOADS[step])
        p, s = point(u, model), trace[step]
        assert (p.power_watts, p.liquid_watts, p.air_watts, p.liquid_share_percent) == (
            s.power_watts, s.liquid_watts, s.air_watts, s.liquid_share_percent)
    rows = share_rows(model)
    for p in rows:
        assert p.liquid_watts + p.air_watts == p.power_watts
    shares = [p.liquid_share_percent for p in rows]
    assert shares == sorted(shares)


def test_the_cube_model_only_moves_the_fans_and_only_between_the_ends():
    for u in (0.25, 0.5, 0.75):
        straight, cube = load_at(u), load_at(u, "cube")
        assert {k for k in straight if straight[k] != cube[k]} == {"fans-cpu", "fans-gpu"}
        assert cube["fans-cpu"] < straight["fans-cpu"]
    assert [p.air_watts for p in share_rows("cube", QUARTERS)] == [1_800, 2_279, 2_783, 3_315, 3_880]


def test_liquid_swings_further_than_air():
    idle, full = point(0), point(1)
    assert round(full.liquid_watts / idle.liquid_watts, 1) == 3.1
    assert round(full.air_watts / idle.air_watts, 1) == 2.2


def test_the_endpoint():
    client = TestClient(app)
    body = client.get("/api/sweep").json()
    assert (body["dellCapturePercent"], body["gpusPerRack"], body["serversPerRack"]) == (70, 96, 12)
    assert len(body["straight"]) == len(body["cube"]) == 21
    assert client.get("/api/sweep?level=1").json()["notes"] != body["notes"]
