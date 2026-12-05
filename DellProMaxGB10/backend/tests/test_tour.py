"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Pro Max with GB10's."""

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


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_is_the_split_step():
    """The narration and the trace make the same claim at the same moment:
    the model one box refused is resident across both, the link is up, and
    there is no switch — and one step earlier nothing was resident."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "split"
    assert state.label == "The model is split across both boxes — half crosses the cable once"
    assert state.link_up and state.switches_between_units == 0
    assert state.memory_pool_gb == 256 and state.address_spaces == 2
    assert state.weights_first_gb > 0 and state.weights_second_gb > 0
    assert state.weights_first_gb + state.weights_second_gb > 128
    assert trace[i - 1].weights_first_gb + trace[i - 1].weights_second_gb == 0


def test_the_signature_step_frames_both_pools_both_ports_and_the_cable():
    step = STEPS[SIGNATURE_STEP_ID]
    assert {"memory-a", "memory-b", "nic-a", "cable", "nic-b"} <= set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_the_first_half_of_the_tour_never_lights_the_second_unit():
    """Until the cable beat the story is one box: no beat before it lights
    a region of the second unit or the cable."""
    ids = list(STEPS)
    for sid in ids[: ids.index("a-cable-not-a-switch")]:
        assert not any(r.endswith("-b") or r == "cable" for r in STEPS[sid].region_ids), sid


def test_the_refusal_beat_is_the_refused_step():
    trace = simulate()
    state = trace[STEPS["a-model-that-does-not"].trace_cursor]
    assert state.phase == "refused" and state.load_refused


def test_the_cable_beat_is_the_link_coming_up():
    trace = simulate()
    step = STEPS["a-cable-not-a-switch"]
    i = step.trace_cursor
    assert trace[i].phase == "linktrain"
    assert (trace[i - 1].memory_pool_gb, trace[i].memory_pool_gb) == (128, 256)
    assert set(step.region_ids) == {"nic-a", "cable", "nic-b"}


def test_the_cost_beat_is_decode_and_is_slower_than_the_baseline_beat():
    trace = simulate()
    cost = trace[STEPS["every-token-crosses"].trace_cursor]
    base = trace[STEPS["a-model-that-fits"].trace_cursor]
    assert cost.phase == "decode" and base.phase == "single"
    assert 0 < cost.tokens_per_second < base.tokens_per_second
    assert cost.cable_kb_per_token > 0 == base.cable_kb_per_token


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), f"{step.id}: levels {sorted(variants)}"
        assert len(variants[1]) > len(variants[5]), step.id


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


def test_dells_claims_are_labelled_as_dells():
    """"A single node" and the 400-billion-parameter figure are Dell's; any
    beat that quotes either says whose it is."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if "single node" in s["script"] or "400 billion" in s["script"]:
                assert "Dell" in s["script"], (level, s["id"])


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "one-box-on-a-desk"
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


def test_pair_endpoint_serves_the_trace():
    client = TestClient(api)
    body = client.get("/api/pair?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert all(s["switchesBetweenUnits"] == 0 for s in body["trace"])
    assert [s["memoryPoolGb"] for s in body["trace"]][-1] == 256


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


def test_the_answer_is_the_claim_the_signature_step_makes():
    """The correct choice says, at every level, what the trace step pinned by
    the signature beat says; no wrong choice does."""
    from app.engine import simulate as _simulate

    reg = registry()
    q = _asking().question
    keywords = ['layer']
    right = next(c for c in q.choices if c.correct)
    for text in reg[right.text].values():
        assert any(k in text.lower() for k in keywords), text
    for wrong in (c for c in q.choices if not c.correct):
        for text in reg[wrong.text].values():
            assert not any(k in text.lower() for k in keywords), text
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    pinned = _simulate()[signature.trace_cursor]
    assert "split by layer" in pinned.description
