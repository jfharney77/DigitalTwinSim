"""Air density from the inlet (DCI-320): ``/api/aircheck``
sets the session's exhaust rises on the room's own air beside the trace's
constant 1.2 kg/m3. The trace does not change."""

from __future__ import annotations

import pytest

from fastapi.testclient import TestClient

from app.engine import air_check, exhaust_rise, simulate
from app.main import app
from twinkit import air

client = TestClient(app)


def test_the_first_column_is_the_trace():
    trace = {s.step: s for s in simulate()}
    rows = air_check(30.0, 0.0)
    assert [r.step for r in rows] == [s.step for s in trace.values() if s.intake_cfm > 0]
    for r in rows:
        assert round(r.constant_rise_c, 1) == pytest.approx(trace[r.step].exhaust_rise_c, abs=0.1)


def test_a_20_c_room_at_sea_level_is_the_constant_within_half_a_percent():
    assert exhaust_rise(77000, 100, air.density(0, 20), 4) == pytest.approx(
        exhaust_rise(77000, 100, digits=4), rel=0.005)


def test_a_warm_or_high_room_runs_a_warmer_exhaust():
    base, warm, high = (air_check(*x)[-2].ideal_rise_c for x in ((20, 0), (35, 0), (20, 2500)))
    assert warm > base and high > warm


def test_the_route():
    body = client.get("/api/aircheck?roomC=35").json()
    assert body["roomC"] == 35 and body["constantKgM3"] == 1.2
    assert body["idealKgM3"] == pytest.approx(1.1455, abs=1e-3)
    assert client.get("/api/aircheck?roomC=80").status_code == 422
