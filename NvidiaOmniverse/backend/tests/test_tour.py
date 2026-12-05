"""The narrated tour (ACTIVE_TWIN_SPEC.md section 6), checked against this
twin's own map and trace. The shared rules live in
``twinkit.testing.assert_tour_invariants``; what stays here is this
twin's."""

from __future__ import annotations

import pathlib
import re

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import ASSET, REVIEW, REVIEW_SPEED, SIM, SIM_SPEED, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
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


def test_the_signature_step_id():
    assert SIGNATURE_STEP_ID == "stronger-opinion-wins"


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_six_to_nine_beats_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_outer_layer_is_the_product_around_the_scene():
    """Layer 0 is the runtime and the storage; the files, the composition
    step and the stage are what is peeled to."""
    layers = layer_map(ANATOMY)
    outer = {rid for rid, n in layers.items() if n == 0}
    assert {KIND[rid] for rid in outer} == {"runtime", "storage"}


def test_the_signature_step_frames_the_whole_argument():
    """The beat lights the winning layer, the two it shadows, the
    composition step and the stage, and the camera holds all of them."""
    step = STEPS[SIGNATURE_STEP_ID]
    assert {REVIEW, SIM, ASSET, "resolver", "stage"} <= set(step.region_ids)
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_signature_step_pins_the_trace_step_making_the_same_claim():
    """The narration and the trace say the same thing at the same moment:
    the stronger opinion wins and no weaker file was rewritten."""
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "resolve"
    assert state.label == "The override joins the stack and the stage is recomposed"
    assert state.composed_max_speed == REVIEW_SPEED
    assert state.winning_layer == REVIEW
    assert state.source_layers_modified_by_others == 0
    assert [o.value for o in state.opinions] == [0.5, 1.5, 2.0]
    assert set(STEPS[SIGNATURE_STEP_ID].region_ids) <= set(state.active_regions)


def test_the_longest_stage_is_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert STEPS[SIGNATURE_STEP_ID].trace_cursor == longest
    sig = STEPS[SIGNATURE_STEP_ID].duration_ms
    assert all(s.duration_ms < sig for s in TOUR.steps if s.id != SIGNATURE_STEP_ID)


def test_the_mute_beat_pins_the_value_coming_back():
    trace = simulate()
    i = STEPS["muted-and-back"].trace_cursor
    assert trace[i].phase == "mute"
    assert trace[i].composed_max_speed == SIM_SPEED
    assert not any(f.changed for f in trace[i].files)
    assert REVIEW not in STEPS["muted-and-back"].region_ids


def test_the_unheard_override_beat_pins_an_unchanged_stage():
    trace = simulate()
    i = STEPS["a-file-off-the-stage"].trace_cursor
    assert trace[i].phase == "override"
    assert trace[i].composed_max_speed == trace[i - 1].composed_max_speed


def test_no_beat_lights_a_file_that_does_not_exist_yet():
    trace = simulate()
    for step in TOUR.steps:
        state = trace[step.trace_cursor]
        for rid in step.region_ids:
            if rid.startswith("layer-"):
                assert rid in state.layers_on_disk, (step.id, rid)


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
    assert base["tour"]["steps"][0]["id"] == "the-map"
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


def test_the_trace_endpoint_serves_the_engine():
    client = TestClient(api)
    body = client.get("/api/compose").json()
    assert len(body["trace"]) == len(simulate())
    step = body["trace"][6]
    assert step["composedMaxSpeed"] == 0.5
    assert step["sourceLayersModifiedByOthers"] == 0
    assert step["fileConversions"] == 0
    assert step["winningLayer"] == "layer-review"
    assert step["files"][0]["onStage"] is True


def test_scripts_carry_no_code_identifiers():
    """Narration is for people: no camelCase field names or internal tour
    vocabulary at any reading level."""
    reg = registry()
    for step in TOUR.steps:
        for level, text in reg[step.script].items():
            assert not re.search(r"\b[a-z]+[A-Z][A-Za-z]*\b", text), (step.id, level)
            assert "signature" not in text.lower(), (step.id, level)


# --- the question before the signature step (spec 29) ----------------------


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


def test_the_answer_is_the_claim_the_signature_step_makes():
    """The losing opinion is shadowed, not removed: the claim the signature step's digests back."""
    phrase = "shadowed, not removed"
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    state = simulate()[signature.trace_cursor]
    assert phrase in f"{state.label} {state.description}"
    assert phrase in right.text
    assert phrase in q.explanation
    for wrong in (c for c in q.choices if not c.correct):
        assert phrase not in wrong.text
