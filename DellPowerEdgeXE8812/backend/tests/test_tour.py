"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the XE8812's."""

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
BRANCHES = {r.id for r in ANATOMY.regions if r.kind == "coldplate"}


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


def test_the_signature_step_pins_full_load():
    """The narration and the trace make the same claim at the same moment
    (compared by label): every watt in liquid, none in air."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.phase == "load"
    assert state.label == "Full load — every watt leaves in liquid"
    assert state.air_watts == 0 and state.liquid_watts == state.it_watts > 0


def test_the_signature_step_lights_the_whole_heat_path():
    """Every branch and the plant that carries their heat away are lit, and
    the camera shows all of them."""
    step = STEPS[SIGNATURE_STEP_ID]
    lit = set(step.region_ids)
    assert BRANCHES <= lit
    assert {"supply-manifold", "return-manifold", "cdu", "facility-water"} <= lit
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in lit:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_liquid_comes_before_power_in_the_tour_too():
    trace = simulate()
    liquid = STEPS["liquid-before-the-first-watt"]
    assert trace[liquid.trace_cursor].flow_lpm > 0
    assert trace[liquid.trace_cursor].it_watts == 0
    assert liquid.trace_cursor < STEPS["vera-boots"].trace_cursor


def test_the_domain_beat_pins_the_fuse():
    trace = simulate()
    step = STEPS["four-and-no-more"]
    state = trace[step.trace_cursor]
    assert state.phase == "fuse" and state.gpus_in_domain == 4
    assert trace[step.trace_cursor - 1].gpus_in_domain == 0
    assert GPUS <= set(step.region_ids)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["every-branch-checked"].trace_cursor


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
    assert base["tour"]["steps"][0]["id"] == "a-rack-with-no-fans"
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


def test_no_beat_mentions_a_fan_as_present():
    """The narration may say there are no fans; it never describes one."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"].lower()
            if "fan" in text:
                assert any(neg in text for neg in ("no fan", "fanless", "no fans")), (level, s["id"])


# --- the question (spec 29) -------------------------------------------------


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
    """The correct choice says same flow, about 10 degrees, nothing to air:
    the trace step the signature beat pins says the same in numbers."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "about 10 degrees" in right.text and "no heat to air" in right.text
    trace = simulate()
    s = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    verify = next(t for t in trace if t.phase == "verify")
    assert verify.it_watts == 0 and s.flow_lpm == verify.flow_lpm > 0
    assert round(s.coolant_rise_c) == 10
    assert s.air_watts == 0 and s.liquid_watts == s.it_watts > 0
