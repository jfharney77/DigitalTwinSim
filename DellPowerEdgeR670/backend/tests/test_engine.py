"""Invariants for the PowerEdge R670 lane-budget engine."""

from __future__ import annotations

import hashlib
import json

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    DRIVE_LANES,
    LANES_PER_SOCKET,
    NIC_GBPS,
    RISERS,
    buildable,
    devices,
    flow,
    link_gbps,
    loads,
    order,
    simulate,
)
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASES = ["pick-chassis", "pick-riser", "pick-cpus", "map-lanes", "verdict", "run-read", "add-second-nic", "done"]
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)


def _phase(p):
    return next(s for s in simulate() if s.phase == p)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as m

    assert_engine_is_pure(m)


def test_pcie5_x4_arithmetic():
    assert link_gbps(4) == pytest.approx(32 * 4 * 128 / 130 / 8)
    assert round(link_gbps(4), 2) == 15.75
    assert round(link_gbps(16), 2) == 63.02


def test_lane_conservation_per_socket():
    """Every device is counted on exactly one socket, and the per-socket
    sums add up to the order's demand."""
    for s in simulate():
        if s.sockets_fitted == 2:
            assert sum(l.demand for l in s.loads) == s.lanes_demand
            for l in s.loads:
                assert l.spare == l.supply - l.demand
                assert l.demand_known <= l.demand


def test_a_buildable_order_never_exceeds_supply():
    for front in (0, 8, 16, 20):
        for rear in (0, 2):
            for riser in RISERS:
                for sockets in (1, 2):
                    st = order(front, rear, riser, sockets, 1)
                    if st.buildable:
                        assert all(l.demand <= l.supply == LANES_PER_SOCKET for l in st.loads)
                        assert not st.dark_devices


def test_the_worked_example_lane_sums():
    assert _phase("pick-riser").lanes_demand == 22 * 4 + 2 * 16 + 16 == 136
    assert _phase("add-second-nic").lanes_demand == 152
    v = _phase("verdict")
    assert v.lanes_supply == 176 and v.buildable
    assert [l.demand for l in v.loads] == [76, 60]


def test_one_socket_lists_the_dark_devices_by_name():
    st = order(20, 2, "rc5", 1, 1)
    assert not st.buildable
    assert "slot-1" in st.dark_devices
    assert len([d for d in st.dark_devices if "bay" in d]) == 11
    assert st.served_gbps > 0  # what is left still serves through OCP A


def test_unpublished_drive_sockets_stay_none():
    for d in devices(20, 2, "rc6"):
        if d.kind == "nvme":
            assert d.socket is None and d.socket_basis == "unpublished" and d.lanes == DRIVE_LANES
        else:
            assert d.socket is not None and d.socket_basis == "third-party"


def test_drive_ceiling_is_the_sum_of_link_ceilings():
    r = _phase("run-read")
    assert r.drive_ceiling_gbps == round(22 * link_gbps(DRIVE_LANES), 2)
    assert r.network_ceiling_gbps == NIC_GBPS
    assert r.served_gbps == min(r.drive_ceiling_gbps, r.network_ceiling_gbps)
    assert round(r.drive_to_network_ratio) == 7


def test_crossing_share_is_half_with_one_nic_and_zero_with_one_per_socket():
    r = _phase("run-read")
    assert r.cross_socket_percent == 50.0 and r.cross_socket_gbps == 25.0
    two = _phase("add-second-nic")
    assert two.cross_socket_gbps == 0.0 and two.network_ceiling_gbps == 2 * NIC_GBPS


def test_flow_with_no_nic_serves_nothing():
    f = flow(devices(20, 2, "rc5"), ())
    assert f.served == 0 and f.cross == 0


def test_loads_and_buildable_with_no_sockets():
    devs = devices(20, 2, "rc5")
    assert loads(devs, 0) == [] and not buildable(devs, 0)


def test_order_rejects_impossible_asks():
    with pytest.raises(ValueError):
        order(20, 2, "rc5", 2, 2)  # RC5 has one OCP slot
    with pytest.raises(ValueError):
        order(20, 2, "rc9", 2, 1)


def test_the_default_trace_is_pinned():
    rows = [
        (s.step, s.phase, s.lanes_supply, s.lanes_demand, [l.demand for l in s.loads], s.buildable,
         s.drive_ceiling_gbps, s.network_ceiling_gbps, s.served_gbps, s.cross_socket_gbps)
        for s in simulate()
    ]
    assert hashlib.sha256(json.dumps(rows).encode()).hexdigest() == PINNED, rows


PINNED = "2e66ad088545bee7f4468ac74c97be9db2ae88b5e0defd7aa049089ba3ea9933"
