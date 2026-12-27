"""The narrated tour, checked against this twin's own map and trace."""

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
    assert_tour_invariants(TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
                           module=app.tour, public_dir=PUBLIC)


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_is_the_trace_step_making_the_same_claim():
    """Thirteen bits for eight times: the beat and the eight-times step say it at once."""
    assert SIGNATURE_STEP_ID == "thirteen-bits-for-eight-times"
    beat = STEPS[SIGNATURE_STEP_ID]
    state = simulate()[beat.trace_cursor]
    assert state.phase == "eight-times"
    assert state.label == "13 bits for eight times: 156 against 19.5 TFLOPS, error x 139"
    assert state.peak_tflops == 156 and state.significand_bits == 11
    assert "13" in beat.script and "eight" in beat.script
    assert set(beat.region_ids) <= set(state.active_regions)


def test_the_one_question_comes_before_the_signature_beat_and_its_answer_is_the_trace():
    ids = [s.id for s in TOUR.steps]
    asked = [s for s in TOUR.steps if s.question]
    assert len(asked) == 1
    assert ids.index(asked[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    correct = [c.text for c in asked[0].question.choices if c.correct]
    assert correct == ["8x."]
    assert simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor].result.speedup == 8


def test_tour_route_serves_every_level():
    client = TestClient(api)
    for level in LEVELS:
        r = client.get(f"/api/tour?level={level}")
        assert r.status_code == 200
        assert [s["id"] for s in r.json()["tour"]["steps"]] == list(STEPS)


def test_tour_narration_is_registered_for_leveling():
    for step in TOUR.steps:
        assert step.script in registry(), step.id
