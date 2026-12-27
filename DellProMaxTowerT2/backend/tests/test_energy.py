"""TI-017: what spare supply headroom costs."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.energy import IDLE_DC_W, energy_response
from app.engine import (
    CPUS, GPUS, PSUS, annual_kwh, efficiency, efficiency_high, fit, upgrade_room, wall_watts,
)
from app.main import app

client = TestClient(app)


def test_idle_dc_is_the_trace_idle_step():
    assert IDLE_DC_W == 85


def test_the_idle_gap_between_500_and_1500_is_about_a_dozen_watts():
    assert wall_watts("psu-1500", 85) - wall_watts("psu-500", 85) == pytest.approx(11.7, abs=0.2)


def test_the_band_starts_at_the_certified_point_and_only_raises_the_light_span():
    for x in (0.2, 0.35, 0.5, 1.0):
        assert efficiency_high(x) == efficiency(x)
    for x in (0.03, 0.05, 0.1, 0.15):
        assert efficiency_high(x) > efficiency(x)


def test_a_supply_that_does_not_fit_has_no_energy_figure():
    assert annual_kwh("psu-360", 85, 417, 6, 2, 250) is None
    for row in energy_response("ultra9-285", "rtx-pro-4000", 6, 2, 250).rows:
        assert row.fits == fit(row.psu_id, "ultra9-285", "rtx-pro-4000").fits
        if not row.fits:
            assert (row.annual_kwh, row.idle_wall_watts, row.annual_diff_kwh) == (None, None, None)


def test_kwh_is_linear_in_hours_and_days():
    def kwh(i, l, d):
        return annual_kwh("psu-750", 85, 417, i, l, d)

    assert kwh(6, 2, 500) == pytest.approx(2 * kwh(6, 2, 250))
    assert kwh(12, 4, 250) == pytest.approx(2 * kwh(6, 2, 250))
    assert kwh(6, 2, 250) == pytest.approx(kwh(6, 0, 250) + kwh(0, 2, 250))
    assert kwh(0, 0, 250) == 0


def test_upgrade_room_agrees_with_fit_for_every_card():
    for psu in PSUS:
        for cpu in CPUS:
            room = upgrade_room(psu, cpu)
            for card in GPUS.values():
                assert fit(psu, cpu, card.id).fits == (room is not None and card.board_w <= room.board_w)


def test_a_larger_supply_that_uses_less_at_load_shows_a_negative_difference():
    rows = {r.psu_id: r for r in energy_response("ultra9-285", "rtx-pro-4000", 6, 2, 250).rows}
    assert rows["psu-500"].reference
    assert rows["psu-1500"].load_diff_watts < 0 < rows["psu-1500"].idle_diff_watts
    # With no idle hours the year's difference stays negative: nothing is clamped.
    loaded = {r.psu_id: r for r in energy_response("ultra9-285", "rtx-pro-4000", 0, 8, 250).rows}
    assert loaded["psu-1500"].annual_diff_kwh < 0


def test_the_gap_and_its_band():
    gap = energy_response("ultra9-285", "rtx-pro-4000", 8, 0, 250).idle_gap
    assert (gap.small_psu_id, gap.large_psu_id) == ("psu-500", "psu-1500")
    assert gap.watts == pytest.approx(11.7, abs=0.2)
    assert gap.high_watts == gap.watts and 2 < gap.low_watts < 4
    assert gap.idle_hours_kwh == pytest.approx(23.4, abs=0.2)   # 2,000 idle hours
    assert gap.all_year_kwh == pytest.approx(102, abs=1)
    # Only the largest supply fits the biggest build: nothing to compare.
    assert energy_response("ultra9-285k", "rtx-pro-6000", 6, 2, 250).idle_gap is None


def test_the_endpoint_validates_build_and_hours():
    body = client.get("/api/energy").json()
    assert body["cpuId"] == "ultra9-285" and len(body["rows"]) == 4
    assert client.get("/api/energy?idleHours=20&loadHours=5").status_code == 422
    assert client.get("/api/energy?idleHours=-1").status_code == 422
    assert client.get("/api/energy?gpu=rtx-5090").status_code == 422
    assert client.get("/api/energy?days=400").status_code == 422


def test_the_prose_is_levelled():
    one, five = (client.get(f"/api/energy?level={n}").json() for n in (1, 5))
    assert one["intro"] != five["intro"] and one["rows"] == five["rows"]
