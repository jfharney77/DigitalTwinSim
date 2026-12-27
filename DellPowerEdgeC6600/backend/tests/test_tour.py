"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the C6600's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.models import PLANT_KINDS
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
FANS = {r.id for r in ANATOMY.regions if r.kind == "cooling"}
PLANT = {r.id for r in ANATOMY.regions if r.kind in PLANT_KINDS}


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


def test_six_to_nine_beats_exterior_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_fault():
    """The narration and the trace say the same thing at the same moment:
    sled 3 is down, the other three are in their operating systems, and no
    neighbour has been disturbed."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "fault"
    assert state.label == "Sled 3 faults; three neighbours never notice"
    assert state.sled_phases == ["os", "os", "failed", "os"]
    assert trace[i - 1].sled_phases == ["os"] * 4
    assert state.neighbours_disturbed == 0
    for sled in (1, 2, 4):
        assert state.sled_watts[sled - 1] == trace[i - 1].sled_watts[sled - 1]


def test_the_signature_step_lights_what_the_trace_lights_minus_the_plant():
    """The beat lights the three surviving lanes and the failed sled's own
    iDRAC: exactly the per-sled regions the trace has active, so the eye
    goes to the neighbours. The camera frames all of them."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert set(step.region_ids) == set(state.active_regions) - PLANT
    assert not any(r.endswith("-s3") and r != "idrac-s3" for r in step.region_ids)
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_plant_beat_lights_the_whole_plant_and_only_the_plant():
    trace = simulate()
    step = STEPS["the-shared-plant"]
    assert set(step.region_ids) == PLANT
    assert trace[step.trace_cursor].phase == "standby"
    assert trace[step.trace_cursor].psus_online == 2


def test_the_controllers_beat_lights_four_idracs():
    trace = simulate()
    step = STEPS["four-controllers"]
    assert set(step.region_ids) == {f"idrac-s{i}" for i in range(1, 5)}
    assert trace[step.trace_cursor].bmcs_up == 4
    assert trace[step.trace_cursor].sleds_in_os == 0


def test_the_first_sled_beat_is_not_lockstep():
    trace = simulate()
    step = STEPS["one-sled-starts"]
    assert trace[step.trace_cursor].sled_phases == ["post", "standby", "standby", "standby"]
    assert {r.rpartition("-")[2] for r in step.region_ids} == {"s1"}


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["four-boots-four-clocks"]
    assert longest == step.trace_cursor
    assert set(step.region_ids) <= set(trace[longest].active_regions)
    assert len(set(trace[longest].sled_phases)) == 3


def test_the_fan_beat_lights_every_fan_and_the_hottest_sled():
    trace = simulate()
    step = STEPS["one-set-of-fans"]
    state = trace[step.trace_cursor]
    assert state.phase == "running"
    hottest = state.sled_watts.index(max(state.sled_watts)) + 1
    assert set(step.region_ids) == FANS | {f"cpu-s{hottest}"}
    assert step.trace_cursor < STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_the_pull_beat_pins_the_service_step_and_lights_nothing_of_sled_3():
    trace = simulate()
    step = STEPS["pulled-and-blanked"]
    state = trace[step.trace_cursor]
    assert state.phase == "service" and state.bmcs_up == 3
    assert not any(r.endswith("-s3") for r in step.region_ids)
    assert set(step.region_ids) <= set(state.active_regions)


def test_no_beat_lights_a_region_the_trace_has_dark():
    """The tour never shows something on that the engine says is off."""
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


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
    assert base["tour"]["steps"][0]["id"] == "four-servers-two-units"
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
        seen[level] = q
    assert seen[3]["prompt"] == _asking().question.prompt
    assert seen[1] != seen[3] != seen[5]


def test_the_answer_is_the_claim_the_signature_step_makes():
    """The correct choice, the explanation and the trace step the signature
    beat pins all carry the same claim, in the same words."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "same state, at the same watts" in right.text
    assert "neighbours" in q.explanation
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "in the same state, at the same watts" in state.description
    for wrong in (c for c in q.choices if not c.correct):
        assert "same state, at the same watts" not in wrong.text
