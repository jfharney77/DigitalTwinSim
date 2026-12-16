"""The write path: a byte kept on several nodes crosses the wire several times."""

import pytest

from app import bandwidth, ingest, views
from app.anatomy import ANATOMY
from app.ingest import COPIES, NETWORKS, SEPARATE, SHARED, simulate_ingest
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ("idle", "write-burst", "wire-full", "steady")
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY, clock="elapsed_seconds")
CASES = [(c, n) for c in COPIES for n in NETWORKS]


@pytest.mark.parametrize("copies,network", CASES)
def test_trace_invariants(copies, network):
    assert_trace_invariants(simulate_ingest(copies, network), PROFILE)


def test_deterministic_and_pure():
    assert_deterministic(simulate_ingest)
    assert_engine_is_pure(ingest)


@pytest.mark.parametrize("copies,network,ceiling", [
    (2, SHARED, 50.0), (3, SHARED, 33.3), (2, SEPARATE, 100.0), (3, SEPARATE, 50.0),
])
def test_write_ceilings(copies, network, ceiling):
    full = next(s for s in simulate_ingest(copies, network) if s.phase == "wire-full")
    assert full.client_write_gbps == ceiling


@pytest.mark.parametrize("copies,network", CASES)
def test_no_direction_of_either_network_passes_its_ceiling(copies, network):
    for s in simulate_ingest(copies, network):
        for flow in (s.wire_in_gbps, s.wire_out_gbps,
                     s.replica_net_in_gbps, s.replica_net_out_gbps):
            assert 0 <= flow <= s.wire_ceiling_gbps == 100
        # Balanced: what arrives is the client's writes and the peers' copies,
        # and everything that arrives is written to a drive.
        assert s.wire_in_gbps + s.replica_net_in_gbps == pytest.approx(
            s.client_write_gbps + s.replica_gbps, abs=0.11)
        assert s.drive_write_gbps == pytest.approx(
            s.client_write_gbps + s.replica_gbps, abs=0.11)
        assert s.wire_out_gbps + s.replica_net_out_gbps == s.replica_gbps
        assert s.drive_write_gbps <= s.drive_write_ceiling_gbps == 240
        if network == SHARED:
            assert s.replica_net_in_gbps == s.replica_net_out_gbps == 0


def test_two_copies_take_writes_at_half_the_read_rate():
    response = views.ingest_response(2, SHARED)
    assert response.write_ceiling_gbps * 2 == response.read_ceiling_gbps == 100
    steady = response.trace[-1]
    assert (steady.drive_write_gbps, steady.drive_write_percent) == (100, 41.7)
    assert round(ingest.hours_to_fill(2, SHARED), 2) == 1.02


def test_erasure_code_ceilings_depend_on_who_splits():
    ec = bandwidth.ec_write_ceiling_gbps
    assert ec(100, 8, 2, True, client_splits=True) == 80
    assert ec(100, 8, 2, False, client_splits=True) == 80
    assert ec(100, 8, 2, True, client_splits=False) == pytest.approx(100 * 8 / 17)
    assert ec(100, 8, 2, False, client_splits=False) == pytest.approx(100 * 8 / 9)
    # One data fragment and one more is two copies, whoever splits it.
    for shared in (True, False):
        assert ec(100, 1, 1, shared, client_splits=False) == bandwidth.write_ceiling_gbps(100, 2, shared)
    rows = {r.id: r for r in views.write_ceilings()}
    assert (rows["ec-node"].shared_gbps, rows["ec-node"].separate_gbps) == (47.1, 88.9)


def test_bad_inputs_are_refused():
    for args in ((4, SHARED), (2, "both")):
        with pytest.raises(ValueError):
            simulate_ingest(*args)
    with pytest.raises(ValueError):
        bandwidth.write_ceiling_gbps(100, 0, True)
