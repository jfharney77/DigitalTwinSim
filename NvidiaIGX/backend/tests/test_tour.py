"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is IGX's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import GLASS_TO_GLASS_MS, ai_stack_regions, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.models import AI_STACK_KINDS, SAFETY_KINDS
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
KIND = {r.id: r.kind for r in ANATOMY.regions}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY,
        simulate(),
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_id_is_the_one_the_course_links():
    assert SIGNATURE_STEP_ID == "safety-off-the-ai-path"


def test_six_to_nine_beats_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    for end in (steps[0], steps[-1]):
        assert end.layer_reveal == 0
        assert (end.camera.w, end.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_stop_with_the_ai_stack_hung():
    """The narration and the trace say the same thing at the same moment:
    the output becomes asserted here, it was not one step before, the AI
    stack is hung, and the counter reads zero."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "stop"
    assert state.label == "Safe stop asserted with the AI stack hung"
    assert state.safe_stop_asserted and not trace[i - 1].safe_stop_asserted
    assert not state.ai_path_alive
    assert set(state.hung_regions) == set(ai_stack_regions())
    assert state.safety_actions_depending_on_ai_stack == 0


def test_the_signature_step_lights_the_safety_chain_only():
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) == {"fsi", "smcu", "safe-stop"}
    assert {KIND[r] for r in step.region_ids} == set(SAFETY_KINDS)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    # The camera frames the lit chain and the hung processors above it.
    for rid in [*step.region_ids, "ccplex", "gpu"]:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_no_beat_after_the_hang_lights_the_ai_stack():
    trace = simulate()
    hang = next(i for i, s in enumerate(trace) if s.phase == "hang")
    for step in TOUR.steps:
        if step.trace_cursor >= hang:
            assert not {KIND[r] for r in step.region_ids} & set(AI_STACK_KINDS), step.id


def test_every_beat_lights_only_what_the_trace_lights():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_the_ledger_beat_pins_the_display_step():
    trace = simulate()
    state = trace[STEPS["glass-to-glass"].trace_cursor]
    assert state.phase == "display"
    assert state.glass_to_glass_ms == GLASS_TO_GLASS_MS == 46


def test_the_hang_beat_pins_the_hang():
    trace = simulate()
    state = trace[STEPS["the-ai-path-hangs"].trace_cursor]
    assert state.phase == "hang" and not state.ai_path_alive
    assert state.machine_moving


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    beat = STEPS["the-window-runs-out"]
    assert longest == beat.trace_cursor
    assert set(beat.region_ids) == {"fsi", "smcu"}
    assert beat.duration_ms > min(s.duration_ms for s in TOUR.steps)


def test_the_last_beat_shows_torque_removed():
    trace = simulate()
    beat = TOUR.steps[-1]
    state = trace[beat.trace_cursor]
    assert state.phase == "safe" and state.torque_removed_ms == 42
    # Torque is off, and the mass has not come to rest yet.
    assert state.machine_moving and state.standstill_ms == 242
    assert "machine" in beat.region_ids and "bmc" in beat.region_ids


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), f"{step.id}: levels {sorted(variants)}"
        assert len(variants[1]) > len(variants[5]), step.id
    intro = reg.get(TOUR.intro)
    assert intro is not None and {1, 3, 5} <= set(intro)


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "two-paths-on-one-board"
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


def _overlap(cam, r) -> float:
    w = min(cam.x + cam.w, r.x + r.w) - max(cam.x, r.x)
    h = min(cam.y + cam.h, r.y + r.h) - max(cam.y, r.y)
    return max(w, 0) * max(h, 0)


def test_every_lit_region_is_on_camera():
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_illustrative_timings_are_labelled():
    """Whenever the narration quotes a duration, it says the figure is
    illustrative, at every authored level."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if any(tok in text for tok in (" ms", "thousandths")):
                assert "illustrative" in text, (level, s["id"])


def _asking():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1, [s.id for s in asking]
    return asking[0]


def test_the_question_sits_on_the_beat_before_the_signature_step():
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


def test_the_answer_is_that_the_stop_needs_none_of_the_hung_stack():
    """The correct choice says none of the AI stack is needed, and the trace
    agrees: at the signature cursor the stop is asserted while the pinned
    description counts zero safety actions that reach the AI stack."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert right.text.startswith("None") and "still hung" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "none of them was needed" in state.description
    assert "zero" in state.description and "It finds zero" in q.explanation
    assert "the count is 2" in state.description and "counts two" in q.explanation
    assert state.label == "Safe stop asserted with the AI stack hung"
