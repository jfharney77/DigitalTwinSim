"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the mouse's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app import mouse
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
BOXES = {r.id: r for r in ANATOMY.regions}
TRACE = simulate()


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY,
        simulate(),
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
        photo_regions=app.tour.PHOTO_REGIONS,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_id_is_the_one_registered():
    assert SIGNATURE_STEP_ID == "half-the-interval-not-the-interval"


def test_the_signature_step_pins_the_wait_for_the_next_report():
    """Narration and trace agree at the same moment: the press is waiting
    for the next report, the average is half the interval, and Dell's
    0.25 ms is the interval."""
    step = STEPS[SIGNATURE_STEP_ID]
    s = TRACE[step.trace_cursor]
    assert s.phase == "report"
    assert s.label == "The wait for the next report: 0.125 ms on average, 0.25 ms at worst"
    assert s.wait_ms == s.interval_ms / 2 == 0.125
    assert s.worst_wait_ms == s.dell_response_ms == 0.25
    script = step.script
    assert "0.125 ms" in script and "0.25 ms" in script
    assert "Dell's \"0.25ms response times\" at 4 kHz is the interval" in script
    assert "saves 0.375 ms" in script


def test_the_signature_step_frames_the_way_out_and_the_interval():
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("controller", "radio", "interval"):
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(step.region_ids) == set(TRACE[step.trace_cursor].active_regions)


def test_the_longest_stage_gets_the_signature_beat():
    longest = max(range(len(TRACE)), key=lambda i: TRACE[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert max(TOUR.steps, key=lambda s: s.duration_ms).id == SIGNATURE_STEP_ID


def test_every_lit_region_is_lit_in_the_trace_at_that_step():
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(TRACE[step.trace_cursor].active_regions), step.id


def test_each_beat_is_pinned_to_the_phase_it_narrates():
    want = {
        "a-mouse-that-reports": "idle",
        "the-press-lands-anywhere": "press",
        "light-not-contacts": "switch",
        "counts-in-the-same-report": "sample",
        SIGNATURE_STEP_ID: "report",
        "every-report-is-paid-for": "dongle",
        "what-the-rate-bought": "host",
    }
    assert {s.id: TRACE[s.trace_cursor].phase for s in TOUR.steps} == want


def test_the_scripts_quote_the_traces_numbers():
    assert "32 hours" in STEPS["a-mouse-that-reports"].script
    assert f"{TRACE[3].counts_per_report:,.0f} counts" in STEPS["counts-in-the-same-report"].script
    assert f"{TRACE[5].drain_relative:.2f} times" in STEPS["every-report-is-paid-for"].script
    assert f"{mouse.runtime_h(8000):.0f} hours" in STEPS["every-report-is-paid-for"].script
    end = STEPS["what-the-rate-bought"].script
    assert "0.375 ms" in end and "88 of 120 hours" in end and "16.5 ms" in end


def test_the_inference_and_the_assumption_are_labelled_at_every_level():
    client = TestClient(api)
    for level in LEVELS:
        steps = {s["id"]: s["script"] for s in client.get(f"/api/tour?level={level}").json()["tour"]["steps"]}
        cost = steps["every-report-is-paid-for"].lower()
        assert "inference" in cost or "guess" in cost or "gives no reason" in cost, level
        counts = steps["counts-in-the-same-report"].lower()
        assert "assum" in counts, level


def test_the_tour_endpoint_serves_the_leveled_tour():
    client = TestClient(api)
    one = client.get("/api/tour?level=1").json()
    five = client.get("/api/tour?level=5").json()
    assert one["layers"] == five["layers"] == layer_map(ANATOMY)
    assert [s["id"] for s in one["tour"]["steps"]] == list(STEPS)
    a = one["tour"]["steps"][4]["script"]
    b = five["tour"]["steps"][4]["script"]
    assert len(a) > len(b)
