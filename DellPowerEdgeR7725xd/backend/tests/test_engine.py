"""The trace invariants and the arithmetic of the R7725xd twin."""

import pytest

from app import bandwidth, engine, lanes, views
from app.anatomy import ANATOMY
from app.engine import LOCAL, NETWORK, simulate
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ("idle", "client-burst", "saturate", "drive-fail", "rebuild", "steady")
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY, clock="elapsed_seconds")


@pytest.mark.parametrize("mode", [LOCAL, NETWORK])
def test_trace_invariants(mode):
    assert_trace_invariants(simulate(mode), PROFILE)


def test_deterministic_and_pure():
    assert_deterministic(simulate)
    for module in (engine, bandwidth, lanes):
        assert_engine_is_pure(module)


def test_link_arithmetic():
    assert round(bandwidth.gen5_link_gbps(4), 2) == 15.75
    assert round(bandwidth.gen5_link_gbps(16), 1) == 63.0
    assert bandwidth.wire_gbps(800) == 100
    assert bandwidth.drive_side_gbps(24, 14.0) == 336
    assert bandwidth.drive_side_gbps(24, 20.0) == pytest.approx(24 * bandwidth.gen5_link_gbps(4))


def test_the_ratio_is_computed_and_is_drive_side_over_wire():
    for mode in (LOCAL, NETWORK):
        for s in simulate(mode):
            assert s.drive_to_wire_ratio == round(s.drive_side_gbps / s.wire_ceiling_gbps, 2)
    assert simulate()[0].drive_to_wire_ratio == 3.36
    by_id = {layout.id: layout for layout in views.layouts()}
    assert (by_id["u2-rated"].ratio, by_id["u2-links"].ratio) == (3.36, 3.78)
    assert by_id["e3s-links"].drive_side_gbps == 630.2
    assert views.threshold_gbps() == 12.5


@pytest.mark.parametrize("mode", [LOCAL, NETWORK])
def test_ledger_bounds_on_every_step(mode):
    for s in simulate(mode):
        assert s.wire_gbps <= s.wire_ceiling_gbps == 100
        assert s.drive_read_gbps <= s.drive_side_gbps + 0.05
        assert s.drive_side_gbps <= 24 * bandwidth.gen5_link_gbps(4)
        assert s.drive_side_gbps <= s.pcie_ceiling_gbps
        assert s.pcie_gbps <= s.pcie_ceiling_gbps
        assert s.wire_gbps == pytest.approx(s.client_gbps + s.rebuild_gbps_on_wire)
        assert s.headroom_gbps == pytest.approx(s.drive_side_gbps - s.drive_read_gbps, abs=0.11)


def test_a_local_rebuild_puts_nothing_on_the_wire():
    states = simulate(LOCAL)
    assert all(s.rebuild_gbps_on_wire == 0 for s in states)
    rebuild = next(s for s in states if s.phase == "rebuild")
    saturated = next(s for s in states if s.phase == "saturate")
    assert rebuild.rebuild_gbps > 0
    assert rebuild.client_gbps == saturated.client_gbps == 100
    assert rebuild.drive_read_gbps == rebuild.drive_side_gbps == 322
    # Eight bytes read for every byte rebuilt, on top of clients and degraded reads.
    failed = next(s for s in states if s.phase == "drive-fail")
    assert rebuild.drive_read_gbps - failed.drive_read_gbps == pytest.approx(8 * rebuild.rebuild_gbps, abs=0.5)


def test_a_network_rebuild_takes_exactly_its_rate_from_the_clients():
    states = simulate(NETWORK)
    rebuild = next(s for s in states if s.phase == "rebuild")
    saturated = next(s for s in states if s.phase == "saturate")
    assert rebuild.rebuild_gbps_on_wire == engine.NETWORK_REBUILD_GBPS
    assert rebuild.client_gbps == saturated.client_gbps - rebuild.rebuild_gbps_on_wire
    assert rebuild.wire_gbps == 100


def test_rebuild_times():
    local, network = views.rebuilds()
    assert local.hours == pytest.approx(15.36 * 1000 / 24.1 / 3600, abs=0.002)
    assert network.hours == pytest.approx(15.36 * 1000 / 25 / 3600, abs=0.001)
    # "About the same time" in the tour's words.
    assert abs(local.hours - network.hours) / network.hours < 0.1
    for mode in (LOCAL, NETWORK):
        states = simulate(mode)
        assert states[-1].elapsed_seconds - 130 == round(engine.rebuild_hours(mode) * 3600)


def test_the_lane_gap_is_an_open_question():
    led = lanes.ledger()
    assert (led.drive_lanes, led.slot_lanes, led.asked, led.offered, led.short) == (96, 80, 176, 128, 48)
    assert lanes.ledger(slots=lanes.REVIEW_SLOTS).asked == lanes.REVIEW_TOTAL_LANES == 160
    assert lanes.TOPOLOGY_DECIDED is False
    assert views.lane_question().decided is False
    assert {i for i, _ in lanes.READINGS} == {"switches", "shared", "per-socket", "review"}


def test_one_figure_with_the_exascale_twin():
    import pathlib

    exascale = pathlib.Path(__file__).resolve().parents[3] / "DellExascale/backend/app/catalog.py"
    assert "800 GbE" in exascale.read_text()
    assert engine.WIRE_GBE == 800


def test_unknown_mode_is_refused():
    with pytest.raises(ValueError):
        simulate("tape")
