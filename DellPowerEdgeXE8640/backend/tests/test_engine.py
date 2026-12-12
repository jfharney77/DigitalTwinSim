"""Full-trace invariants for the XE8640's heat ledger: assert over the whole
trace, on the default run and on the pump-out scenario, no HTTP layer."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import (MAX_ALTITUDE_M, PSU_USABLE_W, SCENARIO_ID,
                        inlet_limit_c, simulate)
from app.main import app as api
from twinkit.testing import (TraceProfile, assert_deterministic,
                             assert_engine_is_pure, assert_trace_invariants)

PHASES = ["off", "power", "cooling", "post", "gpu", "load", "steady"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)
PUMP_OUT = TraceProfile(phases=[*PHASES, "fault", "shutdown"], anatomy=ANATOMY)
RUNS = [None, SCENARIO_ID]


@pytest.mark.parametrize("scenario,profile", [(None, PROFILE), (SCENARIO_ID, PUMP_OUT)])
def test_trace_invariants(scenario, profile):
    assert_trace_invariants(simulate(scenario=scenario), profile)
    assert_deterministic(lambda: simulate(scenario=scenario))


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


@pytest.mark.parametrize("scenario", RUNS)
def test_the_four_invariants_hold_on_every_step(scenario):
    for s in simulate(scenario=scenario):
        assert s.air_watts == s.it_watts, s.label
        assert s.liquid_loop_watts == s.gpu_watts, s.label
        assert s.facility_water_watts == 0, s.label
        assert s.it_watts <= s.psu_usable_watts, s.label
        assert s.it_watts == s.liquid_loop_watts + s.direct_air_watts
        assert s.psu_headroom_watts == s.psu_usable_watts - s.it_watts


def test_three_of_four_supplies_give_8400_watts():
    assert PSU_USABLE_W == 8400
    assert all(s.psu_usable_watts == 8400 for s in simulate())


@pytest.mark.parametrize("metres,limit", [(0, 35.0), (900, 35.0), (1200, 34.0),
                                          (1500, 33.0), (MAX_ALTITUDE_M, 27.8)])
def test_the_inlet_limit_falls_one_degree_per_300_m_above_900_m(metres, limit):
    assert inlet_limit_c(metres) == limit
    assert all(s.inlet_limit_c == limit for s in simulate(altitude_m=metres))


def test_altitude_moves_nothing_but_the_limit():
    drop = {"inlet_limit_c", "altitude_m"}
    assert ([s.model_dump(exclude=drop) for s in simulate(0)]
            == [s.model_dump(exclude=drop) for s in simulate(1500)])


def test_full_load_figures():
    """2,800 W of GPU and 700 W of processor are Dell ceilings; the other
    1,350 W are this twin's estimates."""
    full = simulate()[-1]
    assert full.phase == "steady"
    assert full.gpu_watts == 4 * 700
    assert full.it_watts == 4850
    assert round(full.it_watts / full.psu_usable_watts, 2) == 0.58
    assert 570 <= full.airflow_cfm <= 610


def test_the_pumps_start_before_the_gpus_draw_power():
    for s in simulate():
        if s.gpu_watts:
            assert s.pumps_running == 4, s.label


def test_one_pump_out_keeps_running_with_fans_up_and_two_shut_down():
    trace = simulate(scenario=SCENARIO_ID)
    happy = simulate()
    assert trace[: len(happy)] == happy, "the scenario only appends"
    fault, off = trace[len(happy):]
    assert (fault.phase, fault.pumps_running) == ("fault", 3)
    assert fault.gpu_watts == happy[-1].gpu_watts
    assert fault.it_watts > happy[-1].it_watts, "fans go to full"
    assert "pump-g3" not in fault.active_regions
    assert (off.phase, off.pumps_running, off.gpu_watts) == ("shutdown", 0, 0)


def test_the_api_serves_the_scenario_and_refuses_an_unknown_one():
    client = TestClient(api)
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["power-on", SCENARIO_ID]
    body = client.get(f"/api/poweron?scenario={SCENARIO_ID}&altitude=1500").json()
    assert body["trace"][-1]["phase"] == "shutdown"
    assert body["trace"][-1]["inletLimitC"] == 33.0
    assert client.get("/api/poweron?scenario=nope").status_code == 404
    assert client.get("/api/poweron?altitude=9000").status_code == 422
