"""The narrated tour, checked against this twin's own map and traces."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
        module=app.tour, public_dir=PUBLIC, photo_regions=app.tour.PHOTO_REGIONS,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_is_the_trace_step_making_the_same_claim():
    """The first minute below SNR 20, with the exposure at the frame time."""
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    t = simulate()
    s = t[i]
    assert s.label == "The frame time caps the light"
    assert s.snr < 20 <= t[i - 1].snr
    assert s.frame_time_limited and abs(s.exposure_ms - 1000 / 60) < 1e-9


def test_the_signature_script_quotes_the_engine():
    step = STEPS[SIGNATURE_STEP_ID]
    s = simulate()[step.trace_cursor]
    for value in (f"{s.scene_lux:.0f} lux", f"SNR {s.snr:.1f}", f"{s.electrons:.0f} electrons",
                  f"{s.snr_2160p30:.1f}", f"{s.snr_1080p30:.1f}"):
        assert value in step.script, value


def test_the_signature_step_frames_the_sensor():
    step = STEPS[SIGNATURE_STEP_ID]
    assert "sensor" in step.region_ids
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None and {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id


def test_endpoints():
    client = TestClient(api)
    for level in LEVELS:
        assert client.get(f"/api/tour?level={level}").json()["tour"]["steps"][0]["id"] == "light-path"
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids[0] == "sunset-2160p60"
    assert client.get("/api/call?scenario=nope").status_code == 404
    body = client.post("/api/call", json={"mode": "1080p30", "callMinutes": 10}).json()
    assert len(body["trace"]) == 11 and body["trace"][0]["mode"] == "1080p30"
