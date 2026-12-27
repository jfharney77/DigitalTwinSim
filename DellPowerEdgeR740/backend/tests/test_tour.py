"""The narrated tour, checked against this twin's own map and trace."""

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE
from twinkit.testing import assert_tour_invariants

TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


def test_tour_invariants():
    assert_tour_invariants(TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID, module=app.tour)


def test_the_signature_beat_is_in_the_act_and_is_the_longest():
    step = STEPS[SIGNATURE_STEP_ID]
    assert simulate()[step.trace_cursor].phase == ACT_PHASE
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_signature_beat_lights_what_its_trace_step_lights():
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) & set(simulate()[step.trace_cursor].active_regions)


def test_the_question_comes_just_before_its_answer():
    ids = [s.id for s in TOUR.steps]
    asking = [s.id for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1 and ids.index(asking[0]) == ids.index(SIGNATURE_STEP_ID) - 1


def test_every_beat_keeps_what_it_lights_in_frame():
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        c = step.camera
        for rid in step.region_ids:
            r = boxes[rid]
            ix = max(0.0, min(r.x + r.w, c.x + c.w) - max(r.x, c.x))
            iy = max(0.0, min(r.y + r.h, c.y + c.h) - max(r.y, c.y))
            assert ix * iy >= 0.8 * r.w * r.h, (step.id, rid)


def test_scripts_and_question_are_authored_at_one_three_and_five():
    reg = registry()
    q = next(s.question for s in TOUR.steps if s.question is not None)
    for text in [*(s.script for s in TOUR.steps), q.prompt, q.explanation, *(c.text for c in q.choices)]:
        assert {1, 3, 5} <= set(reg[text]), text


def test_the_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
