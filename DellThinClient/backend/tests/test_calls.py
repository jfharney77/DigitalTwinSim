"""The two call scenarios (TI-024): what runs where, and what stays nowhere."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import calls, engine
from app.anatomy import ANATOMY
from app.call_panel import table
from app.calls import CAMERA_RAW_MBPS, NOT_OFFLOADED, OFFLOADED
from app.engine import data_ledger, scenario_steps, simulate
from app.main import app as api
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["off", "boot", "checkin", "signin", "connect", "invite", "call", "end"]
CALLS = (OFFLOADED, NOT_OFFLOADED)
ZONE = {r.id: r.zone for r in ANATOMY.regions}
client = TestClient(api)


def _call_steps(scenario: str):
    found = [s for s in simulate(scenario) if s.phase == "call"]
    assert found
    return found


@pytest.mark.parametrize("scenario", CALLS)
def test_trace_invariants(scenario):
    assert_trace_invariants(simulate(scenario), TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(lambda: simulate(scenario))


def test_the_call_steps_are_pure():
    assert_engine_is_pure(calls, also_ban=("random",))


@pytest.mark.parametrize("scenario", CALLS)
def test_the_shared_steps_are_the_recorded_sessions(scenario):
    assert simulate(scenario)[:5] == simulate()[:5]


@pytest.mark.parametrize("scenario", CALLS)
def test_no_user_data_on_the_device_and_the_ledger_computes_it(scenario):
    on_device = 0.0
    for raw, state in zip(scenario_steps(scenario), simulate(scenario)):
        on_device += data_ledger(raw["writes"])["device"]
        assert state.user_data_on_device_mb == on_device == 0, state.step


def test_camera_frames_are_volatile():
    for scenario in CALLS:
        (call,) = _call_steps(scenario)
        assert call.frames_in_ram_mb == round(engine.FRAME_MB + calls.CAMERA_FRAME_MB, 3)
        assert simulate(scenario)[-1].frames_in_ram_mb == engine.FRAME_MB


def test_offloaded_media_never_passes_the_datacentre():
    for s in _call_steps(OFFLOADED):
        assert s.media_path[-1] == "meeting-service"
        assert "datacentre" not in {ZONE[r] for r in s.media_path}
        assert s.media_down_mbps > 0


def test_not_offloaded_media_passes_the_hosts():
    for s in _call_steps(NOT_OFFLOADED):
        assert "hosts" in s.media_path
        assert s.media_path[-1] == "meeting-service"
        assert s.media_down_mbps == 0


def test_not_offloaded_costs_more_link_and_more_desktop_cores():
    for a, b in zip(_call_steps(OFFLOADED), _call_steps(NOT_OFFLOADED)):
        assert b.link_mbps > a.link_mbps
        assert b.desktop_cpu_cores > a.desktop_cpu_cores
        assert b.endpoint_cpu_pct < a.endpoint_cpu_pct


def test_the_link_ordering_rests_on_the_display_video_estimate():
    """The note says the ordering holds above about 1.8 Mbit/s of display
    video. Recompute that break-even."""
    (a,) = _call_steps(OFFLOADED)
    (b,) = _call_steps(NOT_OFFLOADED)
    breakeven = a.link_mbps - (b.link_mbps - calls.DISPLAY_VIDEO_MBPS)
    assert breakeven == pytest.approx(1.8)


def test_link_total_is_the_sum_of_what_crosses():
    for scenario in CALLS:
        for s in _call_steps(scenario):
            total = s.camera_uplink_mbps + s.media_down_mbps + s.pixels_down_mbps + s.input_up_kbps / 1000
            assert s.link_mbps == pytest.approx(total)


def test_the_raw_camera_rate_never_crosses_the_link():
    raw = 1280 * 720 * 16 * 30 / 1e6
    assert round(raw) == 442
    assert CAMERA_RAW_MBPS == pytest.approx(raw)
    assert table().camera_raw_mbps == pytest.approx(raw, abs=0.05)
    for scenario in CALLS:
        for s in simulate(scenario):
            for rate in (s.camera_uplink_mbps, s.link_mbps, s.pixels_down_mbps):
                assert rate is None or rate < raw / 50


def test_the_table_reads_the_trace_and_the_thermal_model():
    t = table()
    for row, scenario in zip(t.rows, CALLS):
        (call,) = _call_steps(scenario)
        assert row.link_mbps == call.link_mbps
        assert row.desktop_cpu_cores == call.desktop_cpu_cores
        assert row.endpoint_cpu_pct == call.endpoint_cpu_pct
    assert t.sustained_budget_w == pytest.approx(7.66, abs=0.005)


def test_the_default_answer_carries_no_call_fields():
    body = client.get("/api/session").json()
    assert set(body) == {"trace", "deviceConfigKb", "introTitle", "intro", "viz"}
    for step in body["trace"]:
        assert not {"linkMbps", "mediaPath", "cameraUplinkMbps", "desktopCpuCores"} & set(step)
    assert client.get("/api/session?scenario=session").json() == body


def test_only_call_steps_carry_call_fields():
    for scenario in CALLS:
        for step in client.get(f"/api/session?scenario={scenario}").json()["trace"]:
            assert ("linkMbps" in step) == (step["phase"] == "call")


def test_scenarios_are_listed_and_unknown_ids_are_404():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == list(engine.SCENARIO_IDS)
    for i in ids:
        assert client.get(f"/api/session?scenario={i}").status_code == 200
    assert client.get("/api/session?scenario=nope").status_code == 404


def test_the_call_scenarios_have_their_own_intro():
    """The recorded session's intro promises a link drop and a power cut,
    which a call trace does not have."""
    body = client.get("/api/session?scenario=call-offloaded").json()
    assert body["introTitle"] != client.get("/api/session").json()["introTitle"]
    assert "442" in body["intro"]
