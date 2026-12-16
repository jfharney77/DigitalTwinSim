"""One restricted branch on the shared manifold (DCI-205)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import branches, scenarios
from app.anatomy import ANATOMY
from app.branches import (
    CONSTANT_FLOW,
    CONSTANT_PRESSURE,
    PUMPS,
    branch_flows,
    branch_rises,
    case,
    rack_readings,
    tolerated_k,
)
from app.engine import coolant_rise_c, simulate
from app.main import app
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

# k: (starved L/min, starved rise, other rise, rack L/min, mixed rise)
TABLE = {
    CONSTANT_FLOW: {
        1: (5.70, 8.7, 8.7, 45.6, 8.7),
        2: (4.18, 11.9, 8.4, 45.6, 8.7),
        4: (3.04, 16.4, 8.2, 45.6, 8.7),
        9: (2.07, 24.0, 8.0, 45.6, 8.7),
        # The spec's table says 7.8 for the other seven; the sum is 7.75,
        # which rounds to 7.7 with the shared coolant table and before it.
        100: (0.64, 77.5, 7.7, 45.6, 8.7),
    },
    CONSTANT_PRESSURE: {
        1: (5.70, 8.7, 8.7, 45.6, 8.7),
        2: (4.03, 12.3, 8.7, 43.9, 9.1),
        4: (2.85, 17.5, 8.7, 42.8, 9.3),
        9: (1.90, 26.2, 8.7, 41.8, 9.5),
        100: (0.57, 87.3, 8.7, 40.5, 9.8),
    },
}


@pytest.mark.parametrize("pump", PUMPS)
def test_the_table(pump):
    for k, expected in TABLE[pump].items():
        c = case(float(k), pump)
        assert (c.starved_flow_lpm, c.starved_rise_c, c.other_rise_c,
                c.rack_flow_lpm, c.mixed_rise_c) == expected, (pump, k)


@pytest.mark.parametrize("pump", PUMPS)
def test_eight_normal_branches_are_the_engine(pump):
    flows = branch_flows([1.0] * 8, pump)
    assert flows == pytest.approx([5.7] * 8)
    assert [round(r, 1) for r in branch_rises(flows)] == [8.7] * 8
    assert rack_readings(flows) == (45.6, simulate()[-1].coolant_rise_c)


def test_constant_flow_leaves_the_rack_meter_alone_for_every_k():
    for i in range(1, 2001):
        flows = branch_flows([i / 10] + [1.0] * 7, CONSTANT_FLOW)
        assert rack_readings(flows) == (45.6, coolant_rise_c(26_400, 45.6))


def test_every_branch_sees_the_same_pressure_and_the_position_does_not_matter():
    ks = [1.0, 1.0, 1.0, 1.0, 4.0, 1.0, 1.0, 1.0]
    for pump in PUMPS:
        flows = branch_flows(ks, pump)
        assert [k * q * q for k, q in zip(ks, flows)] == pytest.approx(
            [ks[0] * flows[0] ** 2] * 8)
        assert case(4.0, pump, 4) == case(4.0, pump, 0)
    # The reading the flow meter and thermometer miss: pressure.
    assert case(4.0, CONSTANT_FLOW).manifold_psi > case(1.0, CONSTANT_FLOW).manifold_psi == 16.5
    assert case(4.0, CONSTANT_PRESSURE).manifold_psi == 16.5


@pytest.mark.parametrize("pump", PUMPS)
@pytest.mark.parametrize("limit", [12.0, 15.0])
def test_tolerated_k_against_a_brute_force_search(pump, limit):
    k = 1.0
    while branch_rises(branch_flows([k] + [1.0] * 7, pump))[0] <= limit:
        k += 0.001
    assert tolerated_k(limit, pump) == pytest.approx(k, abs=0.01)


def test_the_tolerated_values():
    """3.32, not the spec's 3.31: the spec used the coolant values typed in
    the engine before the shared table replaced them."""
    assert round(tolerated_k(12.0), 2) == 2.04
    assert round(tolerated_k(15.0), 2) == 3.32
    with pytest.raises(ValueError):
        tolerated_k(8.0)


def test_the_k4_switch_returns_at_sixty_one_at_the_maximum_supply():
    assert case(4.0, CONSTANT_FLOW).return_at_max_supply_c == 61.4


def test_the_scenario_only_adds_a_step():
    healthy, starved = simulate(), scenarios.starved_branch()
    assert starved[:-1] == healthy
    extra = starved[-1]
    assert extra.liquid_watts == extra.it_watts == 26_400 and extra.air_watts == 0
    assert (extra.flow_lpm, extra.coolant_rise_c) == (45.6, 8.7)
    assert extra.branch_flow_lpm[4] == 3.04 and extra.branch_rise_c[4] == 16.4
    assert extra.branch_rise_c.count(8.2) == 7
    profile = TraceProfile(
        phases=["off", "seat", "fill", "verify", "power", "nos", "linktrain",
                "traffic", "steady"],
        anatomy=ANATOMY,
    )
    assert_trace_invariants(starved, profile)
    assert_deterministic(scenarios.starved_branch)


def test_the_new_modules_are_pure():
    assert_engine_is_pure(branches, also_ban=["random"])
    assert_engine_is_pure(scenarios, also_ban=["random"])


def test_the_endpoints():
    client = TestClient(app)
    plain = client.get("/api/bringup").json()["trace"]
    assert client.get("/api/bringup?scenario=healthy").json()["trace"] == plain
    assert all("branchFlowLpm" not in s and "branchRiseC" not in s for s in plain)
    starved = client.get("/api/bringup?scenario=starved-branch").json()["trace"]
    assert starved[:-1] == plain
    assert len(starved[-1]["branchFlowLpm"]) == len(starved[-1]["branchRiseC"]) == 8
    assert client.get("/api/bringup?scenario=nope").status_code == 404
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == ["healthy", "starved-branch", "flow-lost"]
    for level in range(1, 6):
        leveled = client.get(f"/api/bringup?scenario=starved-branch&level={level}").json()["trace"]
        assert leveled[-1]["branchRiseC"][4] == 16.4
        assert all("branchRiseC" not in s for s in leveled[:-1])
    body = client.get("/api/branches?level=1").json()
    assert [p["id"] for p in body["pumps"]] == list(PUMPS)
    assert "do not change at all" in body["pumps"][0]["meterNote"]
