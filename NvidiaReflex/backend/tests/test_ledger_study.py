"""The scanout what-if (DCI-339) and the mouse-rate hook (DCI-347): the
trace is untouched, and the ledger with a monitor and a mouse chosen is the
same ledger with two stages changed."""

from __future__ import annotations

import json
import pathlib

import pytest
from fastapi.testclient import TestClient

from app import engine as e
from app import ledger_study, monitors
from app.ledger_study import DEFAULT_MOUSE_RATE_HZ, ledgers, study
from app.main import app as api
from app.monitors import BY_ID, DEFAULT_MONITOR_ID, MONITORS
from twinkit import displaytiming as dt
from twinkit.reportrate import avg_wait_ms
from twinkit.testing import assert_engine_is_pure

CLIENT = TestClient(api)


def test_the_new_modules_are_pure():
    for module in (monitors, ledger_study):
        assert_engine_is_pure(module)


# DCI-339's table: scanout to mid-screen, Reflex-on total, change from the trace.
SPEC = {
    "constant": (2.0, 23.5, 0.0),
    "144": (3.241, 24.74, 1.24),
    "240": (1.852, 23.35, -0.15),
    "aw2525hm-hdmi": (1.801, 23.30, -0.20),
    "aw2525hm-dp": (1.332, 22.83, -0.67),
}


@pytest.mark.parametrize("monitor_id", list(SPEC))
def test_each_monitors_scanout_and_total(monitor_id):
    scan, total, change = SPEC[monitor_id]
    assert BY_ID[monitor_id].scanout_ms == pytest.approx(scan, abs=0.001)
    row = study(monitor_id)
    assert row.monitor.scanout_ms == pytest.approx(scan, abs=0.001)
    assert row.end_to_end_ms == pytest.approx(total, abs=0.006)
    assert row.change_ms == pytest.approx(change, abs=0.006)
    assert row.saved_ms == 16.5


def test_the_timings_behind_the_table():
    assert [m.timing.v_total for m in MONITORS if m.timing] == [1157, 1215, 1176, 1267]
    assert [round(m.timing.line_time_s * 1e6, 2) for m in MONITORS if m.timing] == [6.0, 3.43, 3.33, 2.47]
    hdmi = BY_ID["aw2525hm-hdmi"].timing
    assert dt.fits(dt.HDMI_TMDS, hdmi) and hdmi.refresh_hz == 255


def test_the_default_is_the_trace_exactly():
    """Option 1 of the spec: SCANOUT_MS stays 2.0 and nothing served before changes."""
    assert e.SCANOUT_MS == 2.0 and DEFAULT_MONITOR_ID == "constant"
    on, off = ledgers(BY_ID[DEFAULT_MONITOR_ID], DEFAULT_MOUSE_RATE_HZ)
    assert on == e.ledger("reflex") and off == e.ledger("off")
    s = study()
    trace = e.simulate()
    assert (s.end_to_end_ms, s.cf_end_to_end_ms) == (trace[-1].click_age_ms, trace[-1].cf_click_age_ms) == (23.5, 40.0)
    assert s.stage_sum_ms == trace[-1].stage_sum_ms == 25.0
    assert s.change_ms == 0 and not any(st.changed for st in s.stages)
    assert s.aim_age_ms_with_frame_warp == e.aim_age_with_frame_warp() == 6.0


def test_the_click_endpoint_did_not_change():
    """The golden store pins the bytes; this pins that the new parameters are
    not read by the trace's route."""
    plain = CLIENT.get("/api/click").json()
    assert CLIENT.get("/api/click?monitor=aw2525hm-dp&mouseRateHz=8000").json() == plain
    assert plain["endToEndMs"] == 23.5 and plain["cfEndToEndMs"] == 40.0


def test_320_hz_is_0_668_ms_under_the_default():
    assert study("aw2525hm-dp").change_ms == -0.668
    assert study("240").change_ms == -0.148


def test_only_scanout_and_what_follows_it_move():
    base = {st.stage: st for st in study().stages}
    for monitor_id in ("144", "aw2525hm-dp"):
        s = study(monitor_id)
        shift = s.monitor.scanout_ms - 2.0
        for st in s.stages:
            b = base[st.stage]
            assert st.changed == (st.stage == "scanout")
            if st.stage == "scanout":
                assert (st.start_ms, st.cf_start_ms) == (b.start_ms, b.cf_start_ms)
                assert st.end_ms - st.start_ms == pytest.approx(s.monitor.scanout_ms, abs=0.001)
            elif st.stage == "photons":
                assert st.start_ms - b.start_ms == pytest.approx(shift, abs=0.001)
                assert st.cf_start_ms - b.cf_start_ms == pytest.approx(shift, abs=0.001)
            else:
                assert st == b


@pytest.mark.parametrize("monitor", [m for m in MONITORS if m.timing], ids=lambda m: m.id)
def test_scanout_does_not_depend_on_the_frame_rate_under_the_ceiling(monitor):
    """The variable-refresh claim: the frame is drawn at the panel's top line
    rate whatever the frame rate, so scanout to mid-screen is half the active
    scan at every frame rate below the monitor's ceiling."""
    half_scan = monitor.timing.active_scan_s * 1e3 / 2
    ceiling_hz = monitor.timing.refresh_hz
    for fps in (30, 48, 60, 90, 100, 120, 143):
        assert fps < ceiling_hz
        gpu_ms = 1000 / fps
        for mode in e.MODES:
            row = e.ledger(mode, gpu=gpu_ms, scanout_ms=monitor.scanout_ms)
            start, end = row["_spans"]["scanout"]
            assert end - start == pytest.approx(half_scan, rel=1e-12)
            assert row["scanout"] == pytest.approx(half_scan, rel=1e-12)
            # The whole frame is drawn inside one frame time of the game.
            assert monitor.timing.active_scan_s * 1e3 < gpu_ms


def test_the_two_savings_side_by_side():
    s = study()
    assert s.monitor_spread_ms == 1.909
    assert s.saved_ms == 16.5
    assert "1.9 ms" in s.summary and "16.5 ms" in s.summary
    slow, fast = study("144"), study("aw2525hm-dp")
    assert slow.end_to_end_ms - fast.end_to_end_ms == pytest.approx(1.909, abs=0.001)
    # Reflex saves the same on every monitor: the monitor is after the queue.
    assert {study(m.id).saved_ms for m in MONITORS} == {16.5}


# --- the mouse-rate hook (DCI-347) -------------------------------------------

def test_the_default_mouse_rate_is_the_engines_constant():
    assert e.USB_POLL_WAIT_MS == avg_wait_ms(DEFAULT_MOUSE_RATE_HZ) == 0.5
    assert ledger_study.peripheral_ms(DEFAULT_MOUSE_RATE_HZ) == e.PERIPHERAL_MS


@pytest.mark.parametrize("rate, wait, total", [
    (125, 4.0, 27.0), (500, 1.0, 24.0), (1000, 0.5, 23.5), (2000, 0.25, 23.25),
    (4000, 0.125, 23.125), (8000, 0.0625, 23.063),
])
def test_a_mouse_rate_moves_the_whole_click_by_its_wait(rate, wait, total):
    s = study(mouse_rate_hz=rate)
    assert s.poll_wait_ms == wait and s.peripheral_ms == 1.0 + wait
    assert s.end_to_end_ms == pytest.approx(total, abs=0.001)
    assert s.saved_ms == 16.5
    assert s.mouse_saved_ms == pytest.approx(0.5 - wait)
    assert [st.stage for st in s.stages if st.changed] == ([] if rate == 1000 else ["peripheral"])


def test_4_khz_buys_three_eighths_of_a_millisecond():
    """The Alienware Pro mouse twin's figure, on this twin's ledger."""
    assert study(mouse_rate_hz=4000).change_ms == -0.375
    assert study(mouse_rate_hz=4000).mouse_saved_ms == 0.375


def test_monitor_and_mouse_add():
    both = study("aw2525hm-dp", 4000)
    assert both.change_ms == pytest.approx(-0.668 - 0.375, abs=0.001)
    assert [st.stage for st in both.stages if st.changed] == ["peripheral", "scanout"]
    # Each row of the table is at the chosen mouse rate.
    assert {m.id: m.change_ms for m in both.monitors}["constant"] == 0.0


# --- the endpoint -----------------------------------------------------------

def test_the_endpoint_serves_the_study():
    body = CLIENT.get("/api/ledger?monitor=aw2525hm-dp").json()
    assert body["monitor"]["scanoutMs"] == 1.332 and body["endToEndMs"] == 22.832
    assert [m["id"] for m in body["monitors"]] == [m.id for m in MONITORS]
    assert body["mouseRateHz"] == 1000
    assert CLIENT.get("/api/ledger?mouseRateHz=4000").json()["endToEndMs"] == 23.125


def test_unknown_monitor_is_404_and_a_bad_rate_is_refused():
    assert CLIENT.get("/api/ledger?monitor=crt").status_code == 404
    assert CLIENT.get("/api/ledger?mouseRateHz=5").status_code == 422
    assert CLIENT.get("/api/ledger?mouseRateHz=100000").status_code == 422


def test_the_notes_are_levelled_and_say_what_the_spec_asked():
    novice = CLIENT.get("/api/ledger?monitor=aw2525hm-dp&level=1").json()
    expert = CLIENT.get("/api/ledger?monitor=aw2525hm-dp&level=5").json()
    assert "drawn top to bottom at the monitor's top speed, even when the game is slower" in novice["scanNote"]
    assert "1267" in expert["scanNote"] and "2.466" in expert["scanNote"]
    assert len(novice["scanNote"]) > len(expert["scanNote"])
    for level in (1, 2, 3, 4, 5):
        body = CLIENT.get(f"/api/ledger?level={level}").json()
        assert body["summary"] and body["scanNote"] and body["mouseNote"]
        assert "estimate" in body["summary"].lower()


def test_the_static_snapshot_list_names_real_monitors():
    cfg = json.loads((pathlib.Path(__file__).resolve().parents[2] / "frontend" / "static.json").read_text())
    assert set(cfg["params"]["monitor"]) == set(BY_ID) - {DEFAULT_MONITOR_ID}
    for rate in cfg["params"]["mouseRateHz"]:
        assert ledger_study.MIN_MOUSE_RATE_HZ <= int(rate) <= ledger_study.MAX_MOUSE_RATE_HZ
