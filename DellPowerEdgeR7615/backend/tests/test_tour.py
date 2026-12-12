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
    """The label is not the speed: the beat and the 6400 MT/s upgrade step say it at once."""
    assert SIGNATURE_STEP_ID == "the-label-is-not-the-speed"
    beat = STEPS[SIGNATURE_STEP_ID]
    state = simulate()[beat.trace_cursor]
    assert state.phase == "upgrade-6400"
    assert state.label == "6400 MT/s DIMMs: the label rises, the speed stays at 4800"
    assert state.dimm_label_mts == 6400 and state.dimm_run_mts == 4800
    assert f"{state.bandwidth_lost_to_label_gbs:g}" in beat.script
    assert set(beat.region_ids) <= set(state.active_regions)


def test_the_one_question_comes_before_the_signature_beat_and_its_answer_is_the_trace():
    ids = [s.id for s in TOUR.steps]
    asked = [s for s in TOUR.steps if s.question]
    assert len(asked) == 1
    assert ids.index(asked[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    correct = [c.text for c in asked[0].question.choices if c.correct]
    assert correct == ["4800 MT/s, the processor's ceiling."]
    assert simulate()[2].dimm_run_mts == 4800


def test_gpu_beats_point_at_refused_and_legal_steps():
    t = simulate()
    assert not t[STEPS["gpus-not-with-big-disks"].trace_cursor].legal
    assert t[STEPS["fans-and-heat-sink"].trace_cursor].legal
    assert not t[STEPS["two-at-most"].trace_cursor].legal


def test_tour_route_serves_every_level():
    client = TestClient(api)
    for level in LEVELS:
        r = client.get(f"/api/tour?level={level}")
        assert r.status_code == 200
        assert [s["id"] for s in r.json()["tour"]["steps"]] == list(STEPS)


def test_tour_narration_is_registered_for_leveling():
    for step in TOUR.steps:
        assert step.script in registry(), step.id
