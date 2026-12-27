"""The narrated tour (ACTIVE_TWIN_SPEC.md section 6), checked against this
twin's own map and trace. The shared rules live in
``twinkit.testing.assert_tour_invariants``; what stays here is the F910's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import BAYS, F600_NODES, F910_NODES, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
BOXES = {r.id: r for r in ANATOMY.regions}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY,
        simulate(),
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
        photo_regions=app.tour.PHOTO_REGIONS,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_six_to_nine_beats_exterior_first():
    """The storyboard shape: 6-9 beats, beat one shows the whole map at layer
    0, beat two peels the first layer, the last closes it back up."""
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_shows_two_pools_under_one_namespace():
    """The joins-the-cluster-not-the-pool beat lights the namespace, both pool
    bars and every node, and nothing of the opened chassis."""
    step = STEPS[SIGNATURE_STEP_ID]
    lit = set(step.region_ids)
    assert {"namespace", "pool-f600", "pool-f910", *F600_NODES, *F910_NODES} == lit


def test_the_signature_step_pins_the_trace_step_that_forms_the_pool():
    """The narration and the trace say the same thing at the same moment."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "pool"
    assert state.label == "Three like nodes form a second node pool"
    assert state.pools == 2 and trace[i - 1].pools == 1
    assert state.namespaces == 1 and state.paths_changed == 0
    assert state.used_f910_tb == 0, "the claim is that nothing has moved yet"
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "only compatible nodes join a pool" in script
    assert f"{state.usable_tb} TB" in script and f"{trace[i - 1].usable_tb} TB" in script


def test_the_beat_before_pins_the_unprovisioned_step():
    trace = simulate()
    state = trace[_asking().trace_cursor]
    assert state.phase == "join"
    assert state.unprovisioned == F910_NODES and state.pools == 1
    assert set(F910_NODES) <= set(_asking().region_ids)


def test_the_opened_node_beat_lights_all_twenty_four_bays():
    step = STEPS["inside-the-f910"]
    assert set(BAYS) <= set(step.region_ids) and len(BAYS) == 24
    assert "24 NVMe" in step.script and "PowerEdge R760" in step.script
    assert simulate()[step.trace_cursor].phase == "rack"


def test_the_policy_beat_lights_the_policy_and_pins_the_policy_step():
    step = STEPS["a-policy-names-the-pool"]
    assert "smartpools" in step.region_ids
    state = simulate()[step.trace_cursor]
    assert state.phase == "policy" and state.moves and state.moves[0].moved_tb == 0


def test_the_longest_stage_gets_a_beat_with_the_clients_lit():
    """The move is the trace's longest stage; the tour stops on it with the
    clients lit, because the claim is that it happens online."""
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    beats = [s for s in TOUR.steps if s.trace_cursor == longest]
    assert beats and trace[longest].moving
    assert {"clients", "smartpools", "backend"} <= set(beats[0].region_ids)
    assert f"{trace[longest].used_f910_tb} terabytes" in registry()[beats[0].script][1]


def test_no_beat_lights_a_node_the_trace_has_not_admitted():
    trace = simulate()
    for step in TOUR.steps:
        state = trace[step.trace_cursor]
        joined = {n for p in state.node_pools for n in p.node_ids}
        lit = {r for r in step.region_ids if r.startswith(("f600-", "f910-"))}
        assert lit <= joined, (step.id, lit - joined)


def test_every_trace_phase_has_a_beat():
    trace = simulate()
    assert {trace[s.trace_cursor].phase for s in TOUR.steps} == {s.phase for s in trace}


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
    assert base["tour"]["steps"][0]["id"] == "one-namespace-one-pool"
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


def test_every_beat_frames_every_region_it_lights():
    """A lit region the camera cuts off is narration pointing at nothing:
    every beat's camera must contain every region it lights."""
    for step in TOUR.steps:
        cam = step.camera
        for rid in step.region_ids:
            r = BOXES[rid]
            assert cam.x - 1e-6 <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, (step.id, rid)
            assert cam.y - 1e-6 <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, (step.id, rid)


def test_scripts_carry_no_internal_labels():
    """Narration is read by people: no 'Signature:' style scaffolding and no
    step numbering, at any level."""
    import re

    reg = registry()
    for step in TOUR.steps:
        for text in reg[step.script].values():
            assert "Signature" not in text, step.id
            assert not re.match(r"\s*(step\s*)?\d+[.:)]", text, re.I), step.id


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


def test_the_correct_choice_is_the_second_pool_the_trace_forms():
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "second node pool" in right.text and "same namespace" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.pools == 2 and state.namespaces == 1
    assert "second pool" in state.description
    assert "F900" in q.explanation and "minimum" in q.explanation


def test_no_photographs_are_shown():
    """None are licensed for this product, so no beat carries one."""
    assert TOUR.photos == [] and app.tour.PHOTO_REGIONS == {}
    assert all(s.photo_id is None for s in TOUR.steps)
