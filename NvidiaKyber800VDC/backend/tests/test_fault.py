"""A short on the 800 V bus (TI-044): ``app/fault.py`` and the page.

The closed forms are checked against a time-stepped integration that shares no
algebra with them, against the spec's acceptance criteria, and against hand
numbers.
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

import app.fault as fault
import app.fault_presets as presets
from app.anatomy import BUS_VOLTS, CF_BUS_VOLTS
from app.main import app as api
from twinkit.testing import assert_engine_is_pure

client = TestClient(api)
INDUCTANCES = (0.5, 2.0, 10.0, 20.0)


def _euler(t_end: float, loop: fault.Loop, steps: int = 40_000):
    """Semi-implicit Euler with the diode clamp: (current, volts, i2t)."""
    dt = t_end / steps
    i, v, i2t = 0.0, loop.volts, 0.0
    for _ in range(steps):
        i += (v - loop.ohms * i) / loop.henries * dt
        v = max(0.0, v - i / loop.farads * dt)
        i2t += i * i * dt
    return i, v, i2t


def test_the_modules_are_pure():
    assert_engine_is_pure(fault)
    assert_engine_is_pure(presets)


@pytest.mark.parametrize("uh", INDUCTANCES)
def test_the_initial_slope_is_v_over_l(uh):
    loop = fault.loop_for(BUS_VOLTS, uh)
    want = BUS_VOLTS / (uh * 1e-6)
    assert fault.initial_slope_a_per_s(loop) == pytest.approx(want)
    for current in (fault.current_amps, fault.stiff_bus_amps):
        assert current(1e-9, loop) / 1e-9 == pytest.approx(want, rel=1e-3)


def test_the_specs_hand_numbers():
    loop = fault.loop_for(BUS_VOLTS, 2.0)
    assert fault.initial_slope_a_per_s(loop) * 1e-6 == pytest.approx(400.0)
    assert fault.current_amps(10e-6, loop) == pytest.approx(4000.0, rel=0.02)


@pytest.mark.parametrize("uh", INDUCTANCES)
@pytest.mark.parametrize("device", fault.BRANCH_DEVICES)
def test_closed_form_agrees_with_euler_at_each_trip_time(uh, device):
    loop = fault.loop_for(BUS_VOLTS, uh)
    t = fault.branch_trip_seconds(device, loop)
    i, v, i2t = _euler(t, loop)
    peak = fault.peak_through(t, loop)
    assert fault.current_amps(t, loop) == pytest.approx(i, rel=0.01, abs=1e-3 * peak)
    assert fault.bus_volts_at(t, loop) == pytest.approx(v, rel=0.01, abs=1.0)
    assert fault.i2t_a2s(t, loop) == pytest.approx(i2t, rel=0.01)


@pytest.mark.parametrize("uh", INDUCTANCES)
def test_let_through_rises_with_trip_time(uh):
    loop = fault.loop_for(BUS_VOLTS, uh)
    values = [fault.i2t_a2s(k * 1e-6, loop) for k in (1, 3, 10, 30, 100, 300, 1000, 3000)]
    assert all(b > a for a, b in zip(values, values[1:]))
    # And never more than the capacitors held, divided by the resistance.
    assert values[-1] <= 0.5 * loop.farads * loop.volts**2 / loop.ohms * (1 + 1e-9)


@pytest.mark.parametrize("uh", INDUCTANCES)
def test_the_54_volt_slope_is_smaller_by_800_over_54(uh):
    r = client.get("/api/fault", params={"inductanceUh": uh}).json()
    assert r["slopeAmpsPerUs"] / r["cfSlopeAmpsPerUs"] == pytest.approx(800 / 54, rel=1e-4)
    a = fault.initial_slope_a_per_s(fault.loop_for(BUS_VOLTS, uh))
    b = fault.initial_slope_a_per_s(fault.loop_for(CF_BUS_VOLTS, uh))
    assert a / b == pytest.approx(800 / 54)


@pytest.mark.parametrize("uh", INDUCTANCES)
@pytest.mark.parametrize("row", fault.ROW_DEVICES)
@pytest.mark.parametrize("device", fault.BRANCH_DEVICES)
def test_a_branch_slower_than_the_row_is_non_selective(device, row, uh):
    loop = fault.loop_for(BUS_VOLTS, uh)
    slower = fault.branch_trip_seconds(device, loop) >= fault.row_trip_seconds(row)
    o = fault.clear(device, row, 1000.0, uh, BUS_VOLTS)
    assert o.selective is not slower
    assert o.cleared_by == ("row" if slower else "branch")
    # The row opening takes the healthy racks with it whatever their hold-up.
    assert o.racks_down == (3 if slower else 0)


def test_the_breaker_race():
    """MCCB under a delayed row breaker: 20 ms of fault and then a recharge."""
    mccb = fault.clear("mccb", "delayed", 10.0, 2.0, BUS_VOLTS)
    recharge = 0.02 * 600.0 / 2000.0
    assert mccb.below_min_ms == pytest.approx((0.020 + recharge) * 1e3)
    assert mccb.selective and mccb.racks_down == 3
    assert fault.clear("mccb", "delayed", 30.0, 2.0, BUS_VOLTS).racks_down == 0
    assert fault.clear("sscb", "delayed", 1.0, 2.0, BUS_VOLTS).racks_down == 0
    fast = fault.clear("mccb", "solid-state", 30.0, 2.0, BUS_VOLTS)
    assert not fast.selective and fast.racks_down == 3


def test_the_fuse_melts_at_its_rating():
    for uh in INDUCTANCES:
        loop = fault.loop_for(BUS_VOLTS, uh)
        t = fault.fuse_clear_seconds(loop)
        assert fault.i2t_a2s(t, loop) == pytest.approx(fault.FUSE_I2T_A2S.value, rel=1e-6)


def test_the_bus_empties_once_and_stays_empty():
    loop = fault.loop_for(BUS_VOLTS, 2.0)
    t0 = fault.bus_empty_seconds(loop)
    assert fault.bus_volts_at(t0 * 0.999, loop) > 0
    assert fault.bus_volts_at(t0 * 1.001, loop) == 0.0
    assert fault.current_amps(t0 * 1.001, loop) == pytest.approx(
        fault.current_amps(t0, loop), rel=0.01)
    # The clamp never beats the stiff-bus bound.
    for t in (1e-6, 1e-4, 1e-3, 2e-2):
        assert fault.current_amps(t, loop) <= fault.stiff_bus_amps(t, loop)


def test_the_route():
    r = client.get("/api/fault").json()
    assert (r["device"], r["row"], r["rideMs"], r["inductanceUh"]) == ("mccb", "delayed", 10.0, 2.0)
    assert r["selected"]["racksDown"] == 3
    assert len(r["outcomes"]) == 18 and len(r["selectivity"]) == 6
    assert all(c["unit"] for c in r["constants"])
    assert "no protection design for Kyber" in r["intro"]
    custom = client.get("/api/fault", params={"ride": 27, "device": "sscb"}).json()
    assert custom["selected"]["rideMs"] == 27 and custom["selected"]["device"] == "sscb"
    assert client.get("/api/fault", params={"device": "relay"}).status_code == 404
    assert client.get("/api/fault", params={"row": "none"}).status_code == 404
    assert client.get("/api/fault", params={"inductanceUh": 0}).status_code == 422
    assert client.get("/api/fault", params={"ride": -1}).status_code == 422


def test_every_reading_level_serves_the_same_numbers():
    base = client.get("/api/fault").json()
    for level in (1, 2, 4, 5):
        r = client.get("/api/fault", params={"level": level}).json()
        assert r["intro"] != base["intro"]
        assert r["selected"]["summary"] != base["selected"]["summary"]
        for key in ("samples", "selectivity", "constants"):
            assert r[key] == base[key]


def test_the_default_power_path_is_untouched():
    """The page is a second model: the trace knows nothing about it."""
    assert "fault" not in client.get("/api/powerpath").json()
    assert math.isfinite(client.get("/api/fault").json()["peakAmps"])


def test_the_wire_names_the_page_reads():
    r = client.get("/api/fault").json()
    assert r["selected"]["letThrough"] > 0 and r["devices"][0]["letThrough"] > 0
