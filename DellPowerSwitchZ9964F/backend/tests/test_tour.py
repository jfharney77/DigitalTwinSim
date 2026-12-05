"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Z9964F-ON's."""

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
LEAVES = {r.id for r in ANATOMY.regions if r.kind == "leaf"}
SPINES = {r.id for r in ANATOMY.regions if r.kind == "spine"}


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


def test_the_signature_step_pins_the_two_tier_ceiling():
    """The narration and the trace say the same thing at the same moment:
    131,072 endpoints on two tiers, where the counterfactual needs three."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "Two tiers, not three: 131,072 endpoints on 768 switches"
    assert state.tiers == 2 and state.cf_tiers == 3
    assert state.endpoints_reachable == 512 * 512 // 2
    assert "ghost-tier" in step.region_ids
    assert LEAVES | SPINES <= set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_signature_frames_the_ghost_and_the_fabric():
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = STEPS[SIGNATURE_STEP_ID].camera
    for rid in STEPS[SIGNATURE_STEP_ID].region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_ghost_beat_is_where_the_tiers_part():
    trace = simulate()
    before = trace[STEPS["k-squared-over-two"].trace_cursor]
    after = trace[STEPS["the-ghost-lights"].trace_cursor]
    assert before.cf_tiers == 2 and before.endpoints_reachable == 32_768
    assert after.cf_tiers == 3 and after.tiers == 2


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["every-lane-trains"].trace_cursor
    assert trace[longest].phase == "linktrain"


def test_the_breakout_beat_is_where_the_radix_appears():
    trace = simulate()
    i = STEPS["breakout-sets-the-radix"].trace_cursor
    assert trace[i].phase == "breakout"
    assert trace[i].breakout_ports == 512 and trace[i - 1].breakout_ports == 0


def test_tiers_are_lit_as_sets():
    for step in TOUR.steps:
        for tier in (LEAVES, SPINES):
            lit = tier & set(step.region_ids)
            assert not lit or lit == tier, step.id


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
    assert base["tour"]["steps"][0]["id"] == "one-switch-one-fabric"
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


def test_dell_percentages_are_labelled_as_dells():
    """The twin computes 70% / a third; Dell's 66.7% / 40% are Dell's claim
    under unpublished assumptions, and every mention says whose they are."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if "66.7" in s["script"]:
                assert "Dell" in s["script"], (level, s["id"])


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/fabric?level=5").json()
    assert body["arithmetic"]["twoTierCeiling"] == 131_072
    assert body["trace"][-1]["cfTiers"] == 3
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


def test_the_correct_choice_is_the_two_tier_build_the_trace_reaches():
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "two tiers" in right.text and "three hops" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "Two tiers, not three" in state.label
    assert "at most three switch hops apart" in state.description
    assert "768 switches" in state.description and "768 switches" in q.explanation
