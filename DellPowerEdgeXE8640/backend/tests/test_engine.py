"""Full-trace invariants for the XE8640's heat ledger: assert over the whole
trace, on the default run and on the pump-out scenario, no HTTP layer."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import (AIR_DENSITY_KG_M3, MAX_ALTITUDE_M, PSU_USABLE_W,
                        SCENARIO_ID, air_density, inlet_limit_c, simulate)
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


def test_altitude_moves_the_limit_and_the_air_but_no_watt():
    drop = {"inlet_limit_c", "altitude_m", "airflow_cfm",
            "air_rise_at_sea_level_flow_k"}
    assert ([s.model_dump(exclude=drop) for s in simulate(0)]
            == [s.model_dump(exclude=drop) for s in simulate(1500)])


def test_air_density_follows_the_isa_pressure_formula():
    assert air_density(0) == AIR_DENSITY_KG_M3
    # ISA pressure at 3,048 m (10,000 ft) is about 69.7 kPa of 101.325.
    assert air_density(3048) / air_density(0) == pytest.approx(0.688, abs=0.001)


@pytest.mark.parametrize("scenario", RUNS)
def test_at_3048_m_the_same_heat_needs_1_45_times_the_air(scenario):
    low, high = simulate(0, scenario), simulate(MAX_ALTITUDE_M, scenario)
    ratio = air_density(0) / air_density(MAX_ALTITUDE_M)
    assert ratio == pytest.approx(1.45, abs=0.01)
    for lo, hi in zip(low, high):
        assert hi.air_watts == lo.air_watts, lo.label
        # CFM is a whole number, so a few-watt step cannot hold two decimals.
        assert abs(hi.airflow_cfm - lo.airflow_cfm * ratio) <= 1.3, lo.label
        if lo.air_watts >= 500:
            assert hi.airflow_cfm / lo.airflow_cfm == pytest.approx(1.45, abs=0.01)
        if lo.air_watts:
            assert lo.air_rise_at_sea_level_flow_k == 15.0
            assert hi.air_rise_at_sea_level_flow_k == 21.8
        else:
            assert hi.air_rise_at_sea_level_flow_k == 0.0


@pytest.mark.parametrize("scenario", RUNS)
def test_the_air_volume_rises_with_altitude(scenario):
    runs = [simulate(m, scenario) for m in range(0, MAX_ALTITUDE_M + 1, 254)]
    for below, above in zip(runs, runs[1:]):
        for a, b in zip(below, above):
            assert b.air_watts == a.air_watts
            assert b.airflow_cfm >= a.airflow_cfm
            if a.air_watts >= 500:
                assert b.airflow_cfm > a.airflow_cfm, a.label


def test_full_load_figures():
    """2,800 W of GPU and 700 W of processor are Dell ceilings; the other
    1,350 W are this twin's estimates."""
    full = simulate()[-1]
    assert full.phase == "steady"
    assert full.gpu_watts == 4 * 700
    assert full.it_watts == 4850
    assert round(full.it_watts / full.psu_usable_watts, 2) == 0.58
    assert full.airflow_cfm == 593
    assert simulate(MAX_ALTITUDE_M)[-1].airflow_cfm == 862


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
