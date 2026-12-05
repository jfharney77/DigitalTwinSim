"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the R770's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.models import HPM_KINDS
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


def test_the_signature_step_pins_verification_with_the_host_dark():
    """The narration and the trace say the same thing at the same moment:
    the firmware becomes verified here, it was not one step before, and the
    host is drawing nothing."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "verify"
    assert state.label == "Host firmware verified before the host gets power"
    assert state.firmware_verified and not trace[i - 1].firmware_verified
    assert state.host_watts == 0 and state.unverified_host_watts == 0
    assert trace[i + 2].host_watts > 0


def test_the_signature_step_lights_the_card_and_its_connector_only():
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) == {"dc-scm", "dc-sci"}
    assert not {KIND[r] for r in step.region_ids} & set(HPM_KINDS)
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    # The camera frames the lit pair and the HPM stem they join, dark.
    for rid in [*step.region_ids, "hpm-stem"]:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_no_beat_lights_the_host_before_the_signature():
    """Up to and including the signature beat, nothing on the HPM with a
    processor or memory in it is lit."""
    for step in TOUR.steps:
        if step.trace_cursor > STEPS[SIGNATURE_STEP_ID].trace_cursor:
            break
        assert not {KIND[r] for r in step.region_ids} & {"cpu", "memory"}, step.id


def test_the_standby_beat_pins_the_first_scm_only_step():
    trace = simulate()
    beat = STEPS["standby-wakes-one-card"]
    state = trace[beat.trace_cursor]
    assert state.phase == "standby"
    assert state.power_watts == state.scm_watts > 0
    assert set(beat.region_ids) == set(state.active_regions)


def test_the_inventory_beat_matches_the_trace():
    trace = simulate()
    beat = STEPS["modules-answer-by-name"]
    state = trace[beat.trace_cursor]
    assert state.phase == "inventory" and state.modules_identified == 15
    assert set(beat.region_ids) == set(state.active_regions)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    beat = STEPS["memory-training"]
    assert longest == beat.trace_cursor
    assert {r.id for r in ANATOMY.regions if r.kind in {"cpu", "memory"}} == set(
        beat.region_ids
    )
    assert beat.layer_reveal == max(layer_map(ANATOMY).values())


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
    assert base["tour"]["steps"][0]["id"] == "two-u-from-above"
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


def test_illustrative_timings_are_labelled():
    """Whenever the narration quotes a duration or a wattage, it says the
    figure is illustrative, at every authored level."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if any(tok in text for tok in ("minute", " W ", "~60 s", "~120 s", "t+300")):
                assert "illustrative" in text, (level, s["id"])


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


def test_the_answer_is_verification_before_host_power():
    """The correct choice puts the check before host power, which is what the
    pinned trace step's ledger shows."""
    reg = registry()
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.firmware_verified and state.host_watts == 0
    assert state.unverified_host_watts == 0
    assert right.text.startswith("Before any host rail is up") and "DC-SCM" in right.text
    assert "before a single host rail is up" in reg[state.description][3]
    assert "before any host rail is up" in q.explanation
