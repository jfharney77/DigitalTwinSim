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
    """Twice the memory, less room: the beat and the two-ceilings step say it at once."""
    assert SIGNATURE_STEP_ID == "twice-the-memory-less-room"
    beat = STEPS[SIGNATURE_STEP_ID]
    state = simulate()[beat.trace_cursor]
    assert state.phase == "two-ceilings"
    assert state.label == "Twice the GPU memory, 7 °C less room: 35 °C against 28 °C"
    assert (state.forty.ceiling_c, state.eighty.ceiling_c) == (35, 28)
    assert (state.forty.gpu_memory_gb, state.eighty.gpu_memory_gb) == (160, 320)
    assert "35" in beat.script and "28" in beat.script
    assert set(beat.region_ids) <= set(state.active_regions)


def test_the_one_question_comes_before_the_signature_beat_and_its_answer_is_the_trace():
    ids = [s.id for s in TOUR.steps]
    asked = [s for s in TOUR.steps if s.question]
    assert len(asked) == 1
    assert ids.index(asked[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    correct = [c.text for c in asked[0].question.choices if c.correct]
    assert correct == ["28 °C."]
    assert simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor].eighty.ceiling_c == 28


def test_tour_route_serves_every_level():
    client = TestClient(api)
    for level in LEVELS:
        r = client.get(f"/api/tour?level={level}")
        assert r.status_code == 200
        assert [s["id"] for s in r.json()["tour"]["steps"]] == list(STEPS)


def test_tour_narration_is_registered_for_leveling():
    for step in TOUR.steps:
        assert step.script in registry(), step.id
