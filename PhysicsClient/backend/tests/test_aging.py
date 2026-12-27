"""Battery aging in PhysicsClient (DCI-063): the API around
``twinkit.battery_aging``. The model's own checks (closed form, monotonicity,
the three lessons) are in ``twinkit/tests/test_battery_aging.py``; these check
that the app serves it honestly and that it never touches the simulator."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import aging as aging_module
from app.aging import PRESET_BY_ID, PRESETS, age_profile
from app.main import app
from app.models import AgingProfile, AgingSegment, DeviceConfig
from twinkit.testing import assert_engine_is_pure


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


def test_aging_module_is_pure():
    assert_engine_is_pure(aging_module)


def test_the_six_presets_and_their_lessons():
    h = {p.id: p.result for p in PRESETS}
    assert len(PRESETS) == 6
    # Holding lower extends a docked pack's life.
    assert h["docked-ac-50"].health_pct > h["docked-ac-80"].health_pct > h["docked-standard"].health_pct
    # Ten degrees costs more than Primarily AC Use saves.
    saved = h["docked-ac-80"].health_pct - h["docked-standard"].health_pct
    heat = h["docked-standard"].health_pct - h["docked-lid-closed"].health_pct
    assert heat > saved > 0
    # Same laptop, two owners: Primarily AC Use buys more than a year to 80 %.
    months = 12 * (h["docked-ac-80"].years_to_80 - h["docked-standard"].years_to_80)
    assert months == pytest.approx(14.5, abs=0.2)
    for r in h.values():
        assert r.health_pct == pytest.approx(100 - r.calendar_loss_pct - r.cycle_loss_pct, abs=0.02)
        assert 50 <= r.battery_health_pct <= 100
        assert r.estimated and "NOT checked" in r.model_source
        assert any("18650 NMC" in n for n in r.notes)
        assert any("ExpressCharge" in n for n in r.notes)


def test_the_result_fits_the_slider_and_only_the_slider():
    for p in PRESETS:
        # The value the panel sets is a legal DeviceConfig field and nothing else changes.
        DeviceConfig(battery_health_pct=p.result.battery_health_pct)
    worn = age_profile(AgingProfile(charge_mode="standard", days=10 * 365, segments=[
        AgingSegment(kind="hold", hours=24, temp_c=45)]))
    assert worn.health_pct < 50 and worn.battery_health_pct == 50


def test_routes(client):
    body = client.get("/api/aging").json()
    assert [p["id"] for p in body["presets"]] == [p.id for p in PRESETS]
    assert body["chargeModes"] == ["standard", "express", "primarily-ac", "adaptive", "custom"]
    novice = client.get("/api/aging?level=1").json()
    assert novice["presets"][0]["summary"] != body["presets"][0]["summary"]
    assert novice["presets"][0]["result"] == body["presets"][0]["result"]
    p = PRESET_BY_ID["mobile-adaptive"]
    r = client.post("/api/age", json=p.profile.model_dump(by_alias=True))
    assert r.status_code == 200 and r.json() == p.result.model_dump(by_alias=True)
    # A day deeper than the held charge is refused, not cut short.
    bad = {"chargeMode": "primarily-ac", "acHoldPct": 60,
           "segments": [{"kind": "hold", "hours": 16}, {"kind": "cycle", "hours": 8, "cycles": 1, "dod": 0.8}]}
    assert client.post("/api/age", json=bad).status_code == 422
    assert client.post("/api/age", json={"chargeMode": "custom", "segments": [{"kind": "hold", "hours": 24}]}).status_code == 422
    assert client.post("/api/age", json={**bad, "acHoldPct": 90}).status_code == 422
    express = {**PRESET_BY_ID["docked-standard"].profile.model_dump(by_alias=True), "chargeMode": "express"}
    assert client.post("/api/age", json=express).json()["healthPct"] == PRESET_BY_ID["docked-standard"].result.health_pct


def test_the_simulator_default_is_untouched(client):
    """The default stays at 100 % health; aging only ever sets the slider."""
    assert DeviceConfig().battery_health_pct == 100
