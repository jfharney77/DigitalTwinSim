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
    """A disk sets the fans: the beat and the fans-settle step say it at the same moment."""
    assert SIGNATURE_STEP_ID == "a-disk-sets-the-fans"
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "fans-settle"
    assert state.label == STEPS[SIGNATURE_STEP_ID].title + ": a rear disk holds them at 87 %"
    assert state.sets_fans == "rear-disk"
    assert "drives-rear" in state.active_regions and "drives-rear" in STEPS[SIGNATURE_STEP_ID].region_ids


def test_each_beat_quotes_its_own_steps_numbers():
    trace = simulate()
    for step_id, field in [("the-front-row", "front_air_c"), ("the-middle-row", "middle_air_c"),
                           ("processors-in-the-wake", "cpu_case_c"), ("rear-disks-in-the-exhaust", "rear_disk_c"),
                           ("heat-in-heat-out", "exhaust_c")]:
        step = STEPS[step_id]
        value = getattr(trace[step.trace_cursor], field)
        assert f"{value}" in step.script, (step_id, value)


def test_every_script_and_the_question_are_authored_at_one_three_and_five():
    reg = registry()
    texts = [s.script for s in TOUR.steps]
    q = [s.question for s in TOUR.steps if s.question]
    assert len(q) == 1
    texts += [q[0].prompt, q[0].explanation, *(c.text for c in q[0].choices)]
    for text in texts:
        variants = reg.get(text)
        assert variants is not None and {1, 3, 5} <= set(variants), text[:60]
        assert len(variants[1]) > len(variants[5]), text[:60]


def test_the_question_sits_before_the_signature_and_its_answer_is_the_rear_disk():
    ids = [s.id for s in TOUR.steps]
    asking = next(s for s in TOUR.steps if s.question)
    assert ids.index(asking.id) == ids.index(SIGNATURE_STEP_ID) - 1
    (correct,) = [c for c in asking.question.choices if c.correct]
    assert "rear disk" in correct.text.lower() or "back" in correct.text


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]
