"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``."""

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
CARDS = {"gpu-31", "gpu-33", "gpu-36", "gpu-38"}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
        module=app.tour, public_dir=PUBLIC,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_six_to_nine_beats_exterior_first_and_last():
    assert 6 <= len(TOUR.steps) <= 9
    assert TOUR.steps[0].layer_reveal == 0 and TOUR.steps[-1].layer_reveal == 0
    first = TOUR.steps[0].camera
    assert (first.w, first.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_pins_the_step_with_the_largest_rise():
    step = STEPS["gpus-breathe-first"]
    assert SIGNATURE_STEP_ID == "gpus-breathe-first"
    trace = simulate()
    state = trace[step.trace_cursor]
    assert state.label == "All cards at full power"
    assert state.processor_inlet_above_room_c == max(s.processor_inlet_above_room_c for s in trace)
    assert round(state.processor_inlet_above_room_c) == 17
    assert CARDS | {"cpu1", "cpu2"} <= set(step.region_ids) <= set(layer_map(ANATOMY))
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_affinity_beat_matches_the_trace_step_making_the_claim():
    state = simulate()[STEPS["each-card-has-a-processor"].trace_cursor]
    assert state.label == "PCIe slots found"
    assert (state.peer_pairs_total, state.peer_pairs_cross_socket) == (6, 4)


def test_the_two_supplies_beat_pins_the_supply_check():
    state = simulate()[STEPS["two-supplies"].trace_cursor]
    assert state.label == "Supplies checked against the load" and state.one_supply_covers
    assert not simulate("dw4-lowline")[STEPS["two-supplies"].trace_cursor].one_supply_covers


def test_the_question_is_asked_before_the_rise_is_on_screen():
    assert simulate()[_asking().trace_cursor].processor_inlet_above_room_c == 0


def test_every_beat_keeps_what_it_lights_in_frame():
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        cam = step.camera
        for rid in step.region_ids:
            r = boxes[rid]
            ix = max(0.0, min(r.x + r.w, cam.x + cam.w) - max(r.x, cam.x))
            iy = max(0.0, min(r.y + r.h, cam.y + cam.h) - max(r.y, cam.y))
            assert ix * iy >= 0.8 * r.w * r.h, (step.id, rid)


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), f"{step.id}: levels {sorted(variants)}"
        assert len(variants[1]) > len(variants[5]), step.id


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "racked"
    assert set(base["layers"]) == {r.id for r in ANATOMY.regions}
    assert base["mapWidth"] == ANATOMY.width
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
        assert all(text.strip() for text in scripts[level])
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]


# --- the question before the signature beat (spec 29) -------------------------

def _asking():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1, [s.id for s in asking]
    return asking[0]


def test_the_question_sits_on_the_beat_before_the_signature_step():
    """So the signature beat is the answer the reader just committed to."""
    ids = [s.id for s in TOUR.steps]
    assert ids.index(_asking().id) == ids.index(SIGNATURE_STEP_ID) - 1


def test_the_question_is_authored_at_one_three_and_five():
    reg = registry()
    q = _asking().question
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        variants = reg.get(text)
        assert variants is not None, f"not wrapped in L(): {text!r}"
        assert {1, 3, 5} <= set(variants), (text, sorted(variants))
        assert len(variants[1]) > len(variants[5]), text


def test_the_endpoint_serves_the_question_at_every_level():
    client = TestClient(api)
    step_id = _asking().id
    seen = {}
    for level in LEVELS:
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        asking = [s for s in steps if s["question"] is not None]
        assert [s["id"] for s in asking] == [step_id]
        q = asking[0]["question"]
        assert [c["correct"] for c in q["choices"]] == [c.correct for c in _asking().question.choices]
        assert q["prompt"].strip() and q["explanation"].strip()
        seen[level] = q
    assert seen[3]["prompt"] == _asking().question.prompt
    assert seen[1] != seen[3] != seen[5]


def test_the_answer_is_what_the_trace_shows():
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    peak = max(s.processor_inlet_c for s in simulate())
    assert str(round(peak)) in right.text
