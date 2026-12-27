"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the SN6000's: the signature beat must stand on the congestion step,
where the fabric is genuinely stressed and still drops nothing."""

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
KIND = {r.id: r.kind for r in ANATOMY.regions}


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
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_congestion_step():
    """The narration and the trace say the same thing at the same moment:
    the busiest link at >=95% and zero packets dropped."""
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "congestion"
    assert state.label.startswith("Congestion")
    assert state.hot_link is not None
    assert state.peak_link_percent >= 95
    assert state.dropped_packets == 0


def test_the_signature_step_frames_the_whole_path_and_the_reflexes():
    """Lossless is a property of the whole two-hop path plus the congestion
    control acting on it; the beat lights all of it and frames all of it."""
    step = STEPS[SIGNATURE_STEP_ID]
    lit = set(step.region_ids)
    assert "telemetry" in lit
    for kind in ("spine", "leaf", "endpoint"):
        assert {rid for rid, k in KIND.items() if k == kind} <= lit, kind
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in lit:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_reroute_follows_the_signature():
    """The storyboard's payoff: the beat after the stress is the reroute,
    and the trace it pins cools the hot link without losing throughput."""
    ids = [s.id for s in TOUR.steps]
    after = TOUR.steps[ids.index(SIGNATURE_STEP_ID) + 1]
    trace = simulate()
    before, now = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor], trace[after.trace_cursor]
    assert now.phase == "reroute"
    assert now.peak_link_percent < before.peak_link_percent
    assert now.fabric_tbps >= before.fabric_tbps


def test_the_longest_stage_gets_a_beat():
    """Link training is the trace's longest stage; the tour stops on it."""
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert trace[longest].phase == "linktrain"
    assert longest in {s.trace_cursor for s in TOUR.steps}


def test_tiers_light_in_lockstep():
    """The tour never lights half a tier: a beat that lights one spine (or
    leaf, or rack) lights all of them, as the engine does."""
    for step in TOUR.steps:
        lit = set(step.region_ids)
        for kind in ("spine", "leaf", "endpoint"):
            tier = {rid for rid, k in KIND.items() if k == kind}
            assert not (lit & tier) or tier <= lit, (step.id, kind)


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
    assert base["tour"]["steps"][0]["id"] == "mesh-from-above"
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


def test_the_two_rack_close_up_cuts_no_block_in_half():
    """The all-reduce beat frames racks 1 and 2 and says so; leaf 3 and rack 3
    must fall wholly outside the frame, not half inside it. The renderer adds
    a 2.5-unit margin on each side of the camera box."""
    cam = STEPS["all-reduce"].camera
    left, right = cam.x - 2.5, cam.x + cam.w + 2.5
    for r in ANATOMY.regions:
        if r.kind not in ("leaf", "endpoint"):
            continue
        inside = left <= r.x and r.x + r.w <= right
        outside = r.x >= right or r.x + r.w <= left
        assert inside or outside, r.id
    shown = {r.id for r in ANATOMY.regions
             if r.kind == "endpoint" and left <= r.x and r.x + r.w <= right}
    assert shown == {"endpoint-e1", "endpoint-e2"}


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
    assert "none is dropped" in right.text
    assert "priority flow control" in q.explanation
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "dropped-packet counter stay at zero" in state.description
    for wrong in (c for c in q.choices if not c.correct):
        assert "none is dropped" not in wrong.text
