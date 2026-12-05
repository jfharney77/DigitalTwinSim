"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is PowerProtect One's."""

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
ASSETS = {r.id for r in ANATOMY.regions if r.kind == "asset"}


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


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 10
    for step in (steps[0], steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_is_the_policy_provisioning_its_storage():
    """The narration and the trace say the same thing at the same moment:
    the policy has made its storage unit and nobody carried anything over."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "The policy makes its own storage unit: no hand-off"
    assert state.phase == "provision"
    assert state.storage_units == 1 and trace[step.trace_cursor - 1].storage_units == 0
    assert state.control_planes == 1 and state.manual_handoffs == 0
    assert {"control-plane", "policy-engine", "su-policy"} <= set(step.region_ids)
    assert set(step.region_ids) == set(state.active_regions)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_signature_frames_both_engines_and_the_control_plane():
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = STEPS[SIGNATURE_STEP_ID].camera
    for rid in STEPS[SIGNATURE_STEP_ID].region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_ghost_is_lit_only_on_beats_whose_trace_step_crosses_a_seam():
    trace = simulate()
    for step in TOUR.steps:
        if "second-console" in step.region_ids:
            assert "second-console" in trace[step.trace_cursor].active_regions, step.id


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["first-full-still-slow"].trace_cursor
    assert trace[longest].phase == "protect"


def test_the_open_beat_lights_no_orchestration():
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    step = STEPS["open-to-other-tools"]
    assert simulate()[step.trace_cursor].phase == "open"
    assert "orchestration" not in {kinds[r] for r in step.region_ids}
    assert "third-party" in step.region_ids


def test_assets_are_lit_as_a_set():
    for step in TOUR.steps:
        lit = ASSETS & set(step.region_ids)
        assert not lit or lit == ASSETS, step.id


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
    assert base["tour"]["steps"][0]["id"] == "one-console-two-engines"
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
    """A beat never spotlights something the camera cannot see: at least a
    fifth of every lit region sits inside the frame."""
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_dells_claim_is_labelled_as_dells():
    """50% is Dell's internal analysis; six is the twin's count. Every
    mention says whose it is."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if "50%" in s["script"] or "half the management" in s["script"]:
                assert "Dell" in s["script"], (level, s["id"])


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/policy?level=5").json()
    assert len(body["seams"]) == 6
    assert body["trace"][-1]["controlPlanes"] == 1
    assert body["trace"][-1]["manualHandoffs"] == 0
    assert body["trace"][-1]["cfHandoffs"] == 6
    assert body["introTitle"]
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path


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
    assert "Saving the policy creates its storage unit" in right.text
    assert "manualHandoffs" in q.explanation
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "Saving the policy creates its storage unit by default" in state.description
    for wrong in (c for c in q.choices if not c.correct):
        assert "Saving the policy creates its storage unit" not in wrong.text
