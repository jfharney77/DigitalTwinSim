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
    assert SIGNATURE_STEP_ID == "resolution-is-an-angle"
    assert state.label == "At 390 mm a pixel is one arc minute: the pixels merge"
    assert state.viewer_distance_mm == 390 and not state.resolvable_pixels
    assert simulate()[state.step - 1].resolvable_pixels
    assert "390 mm" in STEPS[SIGNATURE_STEP_ID].script and "60 pixels per degree" in STEPS[SIGNATURE_STEP_ID].script


def test_the_question_sits_before_the_signature_step_and_matches_it():
    ids = [s.id for s in TOUR.steps]
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1 and ids.index(asking[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    q = asking[0].question
    assert sum(c.correct for c in q.choices) == 1 and "390 mm" in q.explanation
    assert "390" in next(c.text for c in q.choices if c.correct)


def test_the_beats_quote_the_trace():
    trace = simulate()
    tb = trace[STEPS["too-big-for-thunderbolt"].trace_cursor]
    assert str(tb.stream_gbps) in STEPS["too-big-for-thunderbolt"].script
    assert str(tb.link_gbps) in STEPS["too-big-for-thunderbolt"].script
    mdp = trace[STEPS["wide-enough"].trace_cursor]
    assert str(mdp.link_gbps) in STEPS["wide-enough"].script and "79.2%" in STEPS["wide-enough"].script
    desk = trace[STEPS["the-4k-panel-catches-up"].trace_cursor]
    assert desk.phase == "desk" and "97.7" in STEPS["the-4k-panel-catches-up"].script
    assert "61.0" in STEPS["the-4k-panel-catches-up"].script
    assert trace[STEPS["what-6k-buys"].trace_cursor].phase == "scaling"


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
