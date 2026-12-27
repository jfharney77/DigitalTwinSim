"""The narrated tour against this twin's map and trace."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID, module=app.tour, public_dir=PUBLIC
    )
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_pins_the_trace_step_that_makes_the_same_claim():
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert SIGNATURE_STEP_ID == "the-port-sets-the-hertz"
    assert state.label == "HDMI carries 255 Hz with the pixel clock at the port's ceiling"
    assert (state.refresh_hz_delivered, state.pixel_clock_mhz, state.port_ceiling_mhz) == (255, 599.76, 600.0)
    assert "599.76" in STEPS[SIGNATURE_STEP_ID].script and "255" in STEPS[SIGNATURE_STEP_ID].script


def test_the_question_sits_before_the_signature_step_and_matches_it():
    ids = [s.id for s in TOUR.steps]
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1 and ids.index(asking[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    q = asking[0].question
    assert sum(c.correct for c in q.choices) == 1 and "599.76" in q.explanation


def test_the_scan_beat_quotes_the_trace():
    beat = STEPS["the-rate-sets-the-scan"]
    state = simulate()[beat.trace_cursor]
    assert str(state.mid_screen_ms) in beat.script and str(state.line_time_us) in beat.script
    assert str(simulate()[4].mid_screen_ms) in beat.script


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants and {1, 3, 5} <= set(variants), step.id


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
