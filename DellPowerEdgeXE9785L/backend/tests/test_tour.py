"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the XE9785L's."""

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
GPUS = {r.id for r in ANATOMY.regions if r.kind == "gpu"}
NICS = {r.id for r in ANATOMY.regions if r.kind == "network"}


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


def test_the_signature_step_pins_the_mesh():
    """The narration and the trace say the same thing at the same moment:
    all 28 links train here, were zero one step before, and no switch is
    on any path."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "mesh"
    assert state.label == "28 Infinity Fabric links train: every pair one hop apart"
    assert state.links_trained == 28 and trace[i - 1].links_trained == 0
    assert state.switch_hops == 0


def test_the_signature_step_frames_all_eight_gpus_and_nothing_else():
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) == GPUS
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_liquid_beat_comes_before_any_powered_beat():
    trace = simulate()
    liquid = STEPS["liquid-before-silicon"]
    assert trace[liquid.trace_cursor].phase == "coolant"
    assert trace[liquid.trace_cursor].power_watts == 0
    assert liquid.trace_cursor < STEPS["host-boots-first"].trace_cursor


def test_the_nic_beat_follows_the_mesh_and_lights_every_nic():
    trace = simulate()
    nic_step = STEPS["one-nic-per-gpu"]
    assert nic_step.trace_cursor > STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[nic_step.trace_cursor].phase == "fabric"
    assert trace[nic_step.trace_cursor].nics_up == 8
    assert NICS <= set(nic_step.region_ids)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["eight-gpus-wake"].trace_cursor
    assert trace[longest].hbm_gb_online == 2304


def test_gpus_are_lit_as_a_set():
    for step in TOUR.steps:
        lit = GPUS & set(step.region_ids)
        assert not lit or lit == GPUS, step.id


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
    assert base["tour"]["steps"][0]["id"] == "three-ou-from-above"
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


def test_bandwidth_figures_are_stated_with_their_counterpart():
    """Whenever the narration quotes the per-pair link figure, it also gives
    the per-GPU total, so the trade is never half-told."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if "153.6" in s["script"]:
                assert "1,075.2" in s["script"], (level, s["id"])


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


def test_the_answer_is_the_mesh_the_signature_step_trains():
    """The correct choice is the full mesh the trace counts: 28 links, no
    switch hop, and the explanation quotes the engine's two rates."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert (state.links_trained, state.switch_hops) == (28, 0)
    assert f"{state.links_trained} links" in right.text and "no switch" in right.text
    assert "28 Infinity Fabric links" in state.label
    for text in registry()[q.explanation].values():
        assert f"{state.pair_gbps}" in text and "1,075.2" in text
    assert state.gpu_fabric_gbps == 1075.2
