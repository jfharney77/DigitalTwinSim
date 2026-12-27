"""Loss of flow (TI-062): the lumped ride-through sum and the opt-in trace."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import flowloss
from app.anatomy import ANATOMY
from app.engine import rack_flow_lpm, simulate
from app.flowloss import (
    HEADROOM_K,
    START_TEMP_C,
    flow_lost,
    heat_capacity_j_per_k,
    response,
    ride_through_s,
)
from app.main import app
from twinkit import fluids
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = [
    "off", "seat", "fill", "verify", "power", "nos", "linktrain", "traffic",
    "steady", "flowlost", "heating", "warning", "shutdown", "restore",
    "reverify", "repower", "relink",
]
ADDED = len(simulate())


def test_ride_through_scales_with_capacity_and_power():
    base = ride_through_s(3300, 2000, 30)
    assert ride_through_s(3300, 4000, 30) == pytest.approx(2 * base)
    assert ride_through_s(6600, 2000, 30) == pytest.approx(base / 2)
    for bad in ((0, 1, 1), (1, 0, 1), (1, 1, 0)):
        with pytest.raises(ValueError):
            ride_through_s(*bad)


def test_the_default_case_and_the_spec_worked_case():
    cp = fluids.cp(fluids.DOWFROST_30V, 40.0) * 1000
    rho = fluids.rho(fluids.DOWFROST_30V, 40.0) / 1000
    assert heat_capacity_j_per_k() == pytest.approx(1.5 * 385 + 0.34 * rho * cp)
    assert response().default_seconds == 17.5
    # With half a litre trapped instead of NVIDIA's 340 ml: about 23 s.
    assert 20 < ride_through_s(3300, heat_capacity_j_per_k(0.5), 30) < 26


def test_every_offered_setting_is_under_a_minute():
    body = response()
    assert len(body.cases) == len(body.coolant_options_l) * len(body.headroom_options_k)
    assert all(5 < c.seconds < 60 for c in body.cases)


def test_the_scenario_only_adds_steps():
    healthy, lost = simulate(), flow_lost()
    assert lost[: len(healthy)] == healthy
    assert_trace_invariants(lost, TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(flow_lost)


def test_links_are_down_by_the_time_the_limit_is_reached():
    limit = START_TEMP_C + HEADROOM_K
    for s in flow_lost()[ADDED:]:
        if s.coolant_temp_c >= limit:
            assert s.links_up == 0 and s.phase == "shutdown"
    assert any(s.coolant_temp_c == limit for s in flow_lost()[ADDED:])


def test_heat_stored_is_the_integral_of_power_until_shutdown():
    lost = flow_lost()[ADDED:]
    until = next(i for i, s in enumerate(lost) if s.phase == "shutdown")
    joules = 0.0
    for a, b in zip(lost[:until], lost[1 : until + 1]):
        joules += a.it_watts / 8 * (b.seconds_since_flow_lost - a.seconds_since_flow_lost)
    assert lost[until].heat_stored_kj == pytest.approx(joules / 1000, rel=0.01)


def test_no_switch_is_powered_on_without_verified_flow():
    trace = flow_lost()
    for before, after in zip(trace, trace[1:]):
        if before.it_watts == 0 and after.it_watts > 0:
            assert before.flow_lpm == after.flow_lpm == rack_flow_lpm()
            assert before.phase in ("verify", "reverify")
    for s in trace[ADDED:]:
        if s.flow_lpm == 0 and s.it_watts > 0:
            assert s.seconds_since_flow_lost is not None
        if s.phase in ("restore", "reverify"):
            assert s.it_watts == 0


def test_the_module_is_pure():
    assert_engine_is_pure(flowloss, also_ban=["random"])


def test_the_endpoints():
    client = TestClient(app)
    plain = client.get("/api/bringup").json()["trace"]
    assert all("coolantTempC" not in s for s in plain)
    for level in range(1, 6):
        lost = client.get(f"/api/bringup?scenario=flow-lost&level={level}").json()["trace"]
        assert lost[-1]["linksUp"] == 1024
        assert lost[len(plain)]["secondsSinceFlowLost"] == 0
        assert client.get(f"/api/flow-loss?level={level}").json()["defaultSeconds"] == 17.5
