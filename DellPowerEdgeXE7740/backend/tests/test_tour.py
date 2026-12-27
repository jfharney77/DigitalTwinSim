"""The narrated tour, checked against this twin's own maps and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the XE7740's.

The template's photograph test is deleted, not restored: this twin ships no
photographs (none is licensed), and ``test_the_tour_carries_no_photos`` says
so."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY_FULL, anatomy_for
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
TRACE = simulate()
ALL_SLOTS = {r.id for r in ANATOMY_FULL.regions if r.kind == "gpu"}
DW_SLOTS = {r.id for r in anatomy_for("dw").regions if r.kind == "gpu"}
GPU_PSUS = {f"psu-{n}" for n in range(3, 9)}


def test_tour_invariants():
    """Against the sixteen-card map, whose ids are a superset of the
    eight-card map's (pinned in test_anatomy.py)."""
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY_FULL,
        TRACE,
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
        photo_regions=app.tour.PHOTO_REGIONS,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY_FULL))


def test_six_to_nine_beats_exterior_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY_FULL.width, ANATOMY_FULL.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_every_beat_lights_only_regions_of_the_population_it_pins():
    """A beat pinned to a double-wide step lights no even-numbered slot, so
    the map the frontend draws for that step has every region the beat names."""
    for step in TOUR.steps:
        state = TRACE[step.trace_cursor]
        ids = {r.id for r in anatomy_for(state.population).regions}
        assert set(step.region_ids) <= ids, step.id
        slots = ALL_SLOTS & set(step.region_ids)
        if slots:
            assert slots == (DW_SLOTS if state.population == "dw" else ALL_SLOTS), step.id


def test_the_signature_step_frames_the_whole_cage_at_the_deepest_layer():
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) == ALL_SLOTS
    boxes = {r.id: r for r in ANATOMY_FULL.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY_FULL).values())
    assert cam.w < ANATOMY_FULL.width, "a real zoom, not the whole map"


def test_the_signature_step_pins_the_swap():
    """The narration and the trace say the same thing at the same moment:
    sixteen cards replace eight and the accelerator budget is a quarter."""
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state, before = TRACE[i], TRACE[i - 1]
    assert state.phase == "swap"
    assert state.label == "Sixteen single-wide cards replace the eight"
    assert (before.population, state.population) == ("dw", "sw")
    assert (before.cards, state.cards) == (8, 16)
    assert before.accel_watts == 4 * state.accel_watts == 4800
    script = STEPS[SIGNATURE_STEP_ID].script
    for needle in ("1,200 W", "4,800 W", "one quarter of the watts", "4,560 W"):
        assert needle in script, needle


def test_the_longest_stage_gets_a_beat():
    longest = max(range(len(TRACE)), key=lambda i: TRACE[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_the_beats_pin_the_trace_steps_they_describe():
    pins = {
        "one-box-two-zones": "empty",
        "cpu-zone-on-top": "empty",
        "wide-cards-cover-two-slots": "populate",
        "two-zones-eight-supplies": "poweron",
        "air-carries-every-watt": "load",
        "three-hundred-watts-each": "derate",
        "one-supply-fails": "psufail",
        SIGNATURE_STEP_ID: "swap",
        "same-failure-different-answer": "refail",
    }
    assert list(STEPS) == list(pins)
    for step_id, phase in pins.items():
        assert TRACE[STEPS[step_id].trace_cursor].phase == phase, step_id


def test_scripts_speak_the_numbers_of_the_step_they_pin():
    def w(n):
        return f"{n:,} W"

    derate = TRACE[STEPS["three-hundred-watts-each"].trace_cursor]
    script = STEPS["three-hundred-watts-each"].script
    assert w(derate.psu_watts) in script and w(derate.capacity_lost_to_line_watts) in script
    assert f"{derate.derating_per_psu_watts} W" in script
    fail = TRACE[STEPS["one-supply-fails"].trace_cursor]
    assert w(fail.gpu_zone_headroom_watts) in STEPS["one-supply-fails"].script
    last = TRACE[STEPS["same-failure-different-answer"].trace_cursor]
    closing = STEPS["same-failure-different-answer"].script
    assert w(last.gpu_zone_headroom_watts) in closing and w(fail.gpu_zone_headroom_watts) in closing
    assert GPU_PSUS <= set(STEPS["one-supply-fails"].region_ids)


def test_illustrative_grid_assignment_is_labelled_where_it_is_used():
    client = TestClient(api)
    for level in (1, 3):
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        script = next(s["script"] for s in steps if s["id"] == "one-supply-fails")
        assert "illustrat" in script, level


def test_the_tour_carries_no_photos():
    assert TOUR.photos == [] and app.tour.PHOTO_REGIONS == {}
    assert all(s.photo_id is None for s in TOUR.steps)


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
    assert base["tour"]["steps"][0]["id"] == "one-box-two-zones"
    assert set(base["layers"]) == {r.id for r in ANATOMY_FULL.regions}
    assert base["mapWidth"] == ANATOMY_FULL.width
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
    """A beat never spotlights something the camera cannot see: every lit
    region lies wholly inside the frame."""
    boxes = {r.id: r for r in ANATOMY_FULL.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= r.w * r.h - 1e-6, (step.id, rid)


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
    assert "one quarter" in right.text
    assert "one quarter of the watts" in q.explanation
    state = TRACE[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "one quarter of the watts" in state.description
    assert "one quarter of the watts" in STEPS[SIGNATURE_STEP_ID].script
    for wrong in (c for c in q.choices if not c.correct):
        assert "quarter" not in wrong.text
