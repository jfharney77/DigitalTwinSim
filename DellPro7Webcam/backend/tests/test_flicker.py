"""Anti Flicker (TI-011): exposure in whole flicker periods."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app.engine import (
    MODE_SPEC, SCENARIOS, expose, flicker_period_s, lux_for_snr, simulate,
    simulate_scenario,
)
from app.labs import LABS, REFERENCE_SOLUTIONS, grade_scenario
from app.main import app as api
from app.models import ModeSwitch, Scenario
from twinkit.viz import assert_viz

CLIENT = TestClient(api)
LUX = (1, 5, 15, 30, 77, 100, 215, 300, 400, 600, 2000, 20000)
NEW_KEYS = ("antiFlicker", "flickerPeriodMs", "banding", "snrFlickerOff")


def test_the_periods_are_half_the_mains_cycle():
    assert flicker_period_s("off") is None
    assert math.isclose(flicker_period_s("50"), 0.010)
    assert math.isclose(flicker_period_s("60"), 1 / 120)


@pytest.mark.parametrize("hz", ["50", "60"])
@pytest.mark.parametrize("hdr", [False, True])
def test_exposure_is_whole_periods_or_marked_banding_and_never_buys_snr(hz, hdr):
    period = flicker_period_s(hz)
    for mode in MODE_SPEC:
        for lux in LUX:
            off, on = expose(lux, mode, hdr), expose(lux, mode, hdr, period)
            n = on["exposure_s"] / period
            assert on["banding"] or (n >= 1 - 1e-9 and math.isclose(n, round(n))), (mode, lux)
            assert on["exposure_s"] <= off["exposure_s"]
            assert on["snr"] <= off["snr"]
            assert math.isclose(on["electrons"] / off["electrons"], on["exposure_s"] / off["exposure_s"])


@pytest.mark.parametrize("mode, on_ms, off_snr, on_snr", [
    ("2160p60", 10.0, 11.7, 9.0), ("2160p30", 30.0, 16.7, 15.8),
])
def test_the_spec_rows_at_100_lux(mode, on_ms, off_snr, on_snr):
    off, on = expose(100, mode), expose(100, mode, period_s=0.01)
    assert round(on["exposure_s"] * 1000, 1) == on_ms
    assert (round(off["snr"], 1), round(on["snr"], 1)) == (off_snr, on_snr)


def test_the_thresholds_and_the_lamp():
    assert round(lux_for_snr(20, "2160p60", period_s=0.01)) == 477
    assert simulate("sunset-50hz")[0].snr < 20
    end = simulate("lamp-on-50hz")[-1]
    assert round(end.scene_lux) == 215
    assert (round(end.snr, 1), round(end.snr_flicker_off, 1)) == (13.3, 17.3)


@pytest.mark.parametrize("mode", ["2160p60", "2160p30"])
def test_at_60_hz_4k_loses_nothing_at_the_frame_time(mode):
    off = simulate_scenario(Scenario(mode=mode))
    on = simulate_scenario(Scenario(mode=mode, anti_flicker="60"))
    numeric = ("exposure_ms", "exposure_limit_ms", "electrons", "snr", "gain_db",
               "frame_time_limited")
    compared = 0
    for a, b in zip(off, on):
        if a.frame_time_limited:
            compared += 1
            assert [getattr(a, f) for f in numeric] == [getattr(b, f) for f in numeric]
    assert compared > 50


def test_hdr_at_60_fps_on_50_hz_cannot_avoid_banding():
    t = simulate_scenario(Scenario(hdr_on_minute=30, anti_flicker="50"))
    assert not t[29].banding and t[30].banding
    assert math.isclose(t[30].exposure_ms, 1000 / 120)


def test_gain_keeps_the_brightness():
    for s in simulate("sunset-50hz"):
        per_pixel = s.electrons / s.sensor_pixels_per_output
        assert math.isclose(per_pixel * 10 ** (s.gain_db / 20), 1000)


def test_with_the_setting_off_nothing_new_reaches_the_wire():
    r = CLIENT.get("/api/call").json()
    assert all(k not in s for s in r["trace"] for k in NEW_KEYS)
    assert "antiFlicker" not in r["inputs"]
    assert "antiFlicker" not in CLIENT.get("/api/labs").json()[0]["start"]
    assert len(r["viz"]["charts"][0]["fields"]) == 5
    assert CLIENT.post("/api/call", json={"antiFlicker": "off"}).json()["trace"] == r["trace"]


def test_with_the_setting_on_the_wire_and_the_chart_carry_it():
    r = CLIENT.get("/api/call?scenario=sunset-50hz").json()
    assert r["inputs"]["antiFlicker"] == "50"
    assert all(k in s for s in r["trace"] for k in NEW_KEYS)
    assert r["viz"]["charts"][0]["fields"][-1] == "snrFlickerOff"
    assert_viz(r, tolerance=1e-9)
    assert CLIENT.post("/api/call", json={"antiFlicker": "55"}).status_code == 422


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_prose_resolves_at_every_level(level):
    for name in SCENARIOS:
        r = CLIENT.get(f"/api/call?scenario={name}&level={level}")
        assert r.status_code == 200
        assert all(s["description"] for s in r.json()["trace"])


def test_the_lab_reference_with_the_setting_at_both_values():
    """60 Hz costs the reference answer a little and it still passes; 50 Hz
    fails it, and switching a minute earlier at each step passes again."""
    lab = LABS[0].id
    ref = REFERENCE_SOLUTIONS[lab]
    assert grade_scenario(lab, ref.model_copy(update={"anti_flicker": "60"})).passed
    at_50 = grade_scenario(lab, ref.model_copy(update={"anti_flicker": "50"}))
    assert not at_50.passed and 14 < at_50.metrics["minSnr"] < 15
    earlier = Scenario(mode="2160p30", anti_flicker="50", switches=[
        ModeSwitch(minute=28, mode="1080p30"), ModeSwitch(minute=52, mode="720p30")])
    assert grade_scenario(lab, earlier).passed
