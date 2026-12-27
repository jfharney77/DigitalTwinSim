"""What is left for an external drive (TI-025)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.drive as drive
from app.engine import simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def test_drive_module_is_pure():
    assert_engine_is_pure(drive, also_ban=("random",))


def test_ceiling_for_one_two_and_three_screens():
    figures = [drive.drive_ceiling(n, drive.link_mode_for(n)) for n in (1, 2, 3)]
    assert figures == [45.0, 13.0, 21.0]
    # This model's result: the third screen raises the ceiling, via Boost.
    assert figures[2] > figures[1]
    assert [drive.link_mode_for(n) for n in (1, 2, 3)] == [
        "symmetric", "symmetric", "boost",
    ]


def test_ceiling_stops_at_the_pcie_tunnel_limit():
    assert drive.drive_ceiling(0, "symmetric") == drive.PCIE_TUNNEL_GBPS == 64.0


@pytest.mark.parametrize(
    "screens,mode", [(3, "symmetric"), (4, "boost"), (-1, "boost"), (1, "turbo")]
)
def test_ceiling_refuses_what_does_not_fit(screens, mode):
    with pytest.raises(ValueError):
        drive.drive_ceiling(screens, mode)


def test_segments_plus_free_equal_the_capacity_both_ways():
    for state, row in zip(simulate(), drive.step_ceilings(), strict=True):
        segments = (
            state.display_gbps + state.usb_gbps
            + state.ethernet_gbps + state.pcie_gbps
        )
        assert row.down_free_gbps >= 0 and row.up_free_gbps >= 0
        assert segments + row.down_free_gbps == pytest.approx(state.link_down_gbps)
        assert state.upstream_gbps + row.up_free_gbps == pytest.approx(
            state.link_up_gbps
        )


def test_the_authored_backup_is_never_above_the_ceiling():
    backups = [
        (s, r) for s, r in zip(simulate(), drive.step_ceilings()) if s.pcie_gbps
    ]
    assert backups
    for state, row in backups:
        assert state.pcie_gbps <= row.ceiling_gbps


def test_the_preview_uses_the_traffic_of_the_steady_state():
    steady = simulate()[-1]
    assert (steady.usb_gbps, steady.ethernet_gbps) == (
        drive.USB_GBPS, drive.ETHERNET_GBPS,
    )
    assert drive.step_ceilings()[-1].ceiling_gbps == drive.drive_ceiling(3, "boost")


def test_the_return_path_halves_when_boost_engages():
    states = simulate()
    first = next(i for i, s in enumerate(states) if s.bandwidth_boost)
    assert (states[first - 1].link_up_gbps, states[first].link_up_gbps) == (80, 40)


def test_route_is_served_and_leveled():
    body = client.get("/api/drive-budget").json()
    assert [r["ceilingGbps"] for r in body["screens"]] == [45, 13, 21]
    assert len(body["steps"]) == len(simulate())
    novice = client.get("/api/drive-budget?level=1").json()
    assert novice["orderNote"] != body["orderNote"]
    assert novice["screens"] == body["screens"]
