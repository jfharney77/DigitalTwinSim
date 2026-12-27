"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the R9810's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate, snc
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
KIND = {r.id: r.kind for r in ANATOMY.regions}
BOARD = {r.id for r in ANATOMY.regions if r.kind in {"cpu", "memory"}}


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


def test_the_signature_step_pins_the_running_workload_with_nothing_crossing():
    """The narration and the trace say the same thing at the same moment:
    the workload is running, this machine's count is zero, and the
    counterfactual's is not."""
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "run"
    assert state.label == "The workload runs: no access crosses a socket"
    assert state.memory_accesses_m > 0
    assert state.cross_socket_accesses_m == 0
    assert state.cf_cross_socket_percent == 35
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "zero" in script and "35 percent" in script


def test_the_signature_step_lights_the_processor_and_all_its_memory():
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) == BOARD
    assert BOARD <= set(simulate()[step.trace_cursor].active_regions)
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_every_beat_lights_only_what_the_trace_lights():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    beat = STEPS["sixteen-channels-one-socket"]
    assert longest == beat.trace_cursor
    assert set(beat.region_ids) == BOARD
    assert beat.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_topology_beat_pins_the_one_node_step():
    trace = simulate()
    state = trace[STEPS["one-node"].trace_cursor]
    assert state.phase == "topology" and state.numa_nodes == 1


def test_the_last_beat_states_the_limits():
    """The closing narration carries the costs, at every authored level."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        last = body["tour"]["steps"][-1]["script"]
        assert "2027" in last and "illustrative" in last, level
        assert "41" in last, level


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
    assert base["tour"]["steps"][0]["id"] == "one-socket-from-above"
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


def test_illustrative_figures_are_labelled():
    """Whenever the narration quotes a duration or a wattage, it says the
    figure is illustrative, at every authored level."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if any(tok in text for tok in ("minute", " W ", "~180 s", "~220 W")):
                assert "illustrative" in text, (level, s["id"])


# --- the question before the signature beat (spec 29) -------------------------

SNC_STEP_ID = "more-crossings-less-waiting"


def _asking():
    """The question the signature beat answers. A second one, on the
    signature beat itself, asks about sub-NUMA clustering (DCI-219)."""
    asking = [s for s in TOUR.steps if s.question is not None]
    assert [s.id for s in asking] == ["one-node", SIGNATURE_STEP_ID]
    return asking[0]


def test_the_sub_numa_beat_asks_first_and_quotes_the_engine():
    ids = [s.id for s in TOUR.steps]
    assert ids.index(SNC_STEP_ID) == ids.index(SIGNATURE_STEP_ID) + 1
    q = STEPS[SIGNATURE_STEP_ID].question
    reg = registry()
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices),
                 STEPS[SNC_STEP_ID].script]:
        assert {1, 3, 5} <= set(reg.get(text, ())), text
    (right,) = [c for c in q.choices if c.correct]
    assert "falls" in right.text

    snc4 = next(m for m in snc().modes if m.id == "snc4")
    run = snc4.trace[STEPS[SNC_STEP_ID].trace_cursor]
    assert run.phase == "run" and run.cross_socket_accesses_m == 0
    assert run.mean_latency_multiple < run.snc_off_latency_multiple
    script = STEPS[SNC_STEP_ID].script
    for quoted in (f"{run.cross_domain_percent} percent",
                   f"{run.mean_latency_multiple:.3f}",
                   f"{run.snc_off_latency_multiple:.3f}", "illustrative", "to confirm"):
        assert quoted in script, quoted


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
        assert [s["id"] for s in asking] == [step_id, SIGNATURE_STEP_ID]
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
    keywords = ['none at all', 'zero']
    right = next(c for c in q.choices if c.correct)
    for text in reg[right.text].values():
        assert any(k in text.lower() for k in keywords), text
    for wrong in (c for c in q.choices if not c.correct):
        for text in reg[wrong.text].values():
            assert not any(k in text.lower() for k in keywords), text
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    pinned = _simulate()[signature.trace_cursor]
    assert "it is 0" in pinned.description
