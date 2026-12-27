"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the deskside agent's."""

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
BOXES = {r.id: r for r in ANATOMY.regions}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY,
        simulate(),
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
    )


def test_the_signature_step_id_is_the_assigned_one():
    assert SIGNATURE_STEP_ID == "nothing-leaves-the-desk"


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0
    assert (steps[-1].camera.w, steps[-1].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_refusal():
    """Narration and trace agree at the same moment: the agent has asked to
    send the documents out, the policy has said no, and nothing was sent."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].label == "Refused — the documents stay on the desk"
    assert trace[i].decision == "deny" and not trace[i].action_executed
    assert trace[i].actions_refused == 1 and trace[i - 1].actions_refused == 0
    assert trace[i].tokens_sent_to_cloud == 0
    assert trace[i].actions_outside_policy == 0


def test_the_signature_step_shows_the_whole_path_and_leaves_the_cloud_dark():
    """The camera holds the agent, the policy, the boundary and the cloud
    in one frame; the boundary is lit, the cloud is not."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("agent", "policy", "boundary", "cloud", "data"):
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert {"policy", "boundary"} <= set(step.region_ids)
    assert "cloud" not in step.region_ids
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_cloud_is_lit_on_no_beat():
    assert all("cloud" not in s.region_ids for s in TOUR.steps)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["one-token-rate"]
    assert longest == step.trace_cursor
    assert "queue" in step.region_ids


def test_beats_light_only_what_the_trace_lights():
    """A beat may light fewer regions than its trace step, never others."""
    trace = simulate()
    for step in TOUR.steps:
        lit = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= lit, (step.id, set(step.region_ids) - lit)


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
    assert base["tour"]["steps"][0]["id"] == "a-desk-and-an-outside"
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
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = BOXES[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_the_enforcement_behaviour_is_attributed_to_nvidias_documentation():
    """At the standard level the beat that describes the block says where
    that behaviour is documented, and admits the zero is a configuration."""
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "NVIDIA documents" in script
    assert "open policy" in script


def test_agent_endpoint_serves_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/agent?level=1").json()
    refused = body["trace"][STEPS[SIGNATURE_STEP_ID].trace_cursor]
    for key in ("tokensSentToCloud", "actionsOutsidePolicy", "actionTool",
                "actionTarget", "decision", "actionExecuted", "actionsRequested",
                "actionsAllowed", "actionsRefused", "awaitingOperator",
                "promptTokensRead", "tokensGenerated", "localTokensPerSecond",
                "tasksAhead", "queueWaitSeconds", "taskSeconds", "filesRead",
                "filesWritten", "cloudEquivalentUsd", "cycleCost", "activeRegions"):
        assert key in refused, key
    assert refused["decision"] == "deny" and refused["actionExecuted"] is False
    assert all(s["tokensSentToCloud"] == 0 for s in body["trace"])
    assert all(s["actionsOutsidePolicy"] == 0 for s in body["trace"])
    for key in ("tokensPerTask", "cloudUsdPerMillionTokens", "cloudEquivalentUsdPerTask",
                "serviceSecondsPerTask", "tasksPerDayCeiling",
                "cloudEquivalentUsdPerDayAtCeiling", "daysPerTenThousandUsdAtCeiling",
                "daysPerTenThousandUsdAtOneTenth"):
        assert key in body["economics"], key
    assert body["economics"]["tokensPerTask"] == 32700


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


def test_the_answer_is_the_refusal_the_signature_step_shows():
    """The correct choice is the refusal, and the explanation and the pinned
    trace step both say the decision is deny and the cloud counter is zero."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "refused and not executed" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    for text in (q.explanation, state.description):
        assert "the decision is deny" in text
        assert "19,800 tokens" in text
    assert state.label.startswith("Refused")
