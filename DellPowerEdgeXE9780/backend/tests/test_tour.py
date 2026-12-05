"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the XE9780's."""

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
NICS = {r.id for r in ANATOMY.regions if r.kind == "supernic"}
PORTS = {r.id for r in ANATOMY.regions if r.kind == "fabricport"}
SLOTS = {r.id for r in ANATOMY.regions if r.kind == "slot"}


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


def test_the_signature_step_pins_the_on_board_ports():
    """The narration and the trace say the same thing at the same moment:
    all eight ports come up here, were down one step before, and no PCIe
    slot carries any of them."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "ports"
    assert state.label == (
        "Eight on-board ports train: the network leaves from the GPU board"
    )
    assert state.gpu_fabric_ports_up == 8 and trace[i - 1].gpu_fabric_ports_up == 0
    assert state.pcie_slots_used_for_gpu_networking == 0
    assert set(STEPS[SIGNATURE_STEP_ID].region_ids) <= set(state.active_regions)


def test_the_signature_step_lights_every_supernic_and_port_and_no_slot():
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) == NICS | PORTS
    assert not SLOTS & set(step.region_ids)
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_slots_get_a_beat_before_the_ports_do():
    """The tour counts the four card slots while the host boots, then
    shows where their old job went."""
    slots_step = STEPS["host-and-four-slots"]
    assert SLOTS <= set(slots_step.region_ids)
    assert slots_step.trace_cursor < STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert simulate()[slots_step.trace_cursor].phase == "post"


def test_the_air_beat_comes_before_any_gpu_beat():
    trace = simulate()
    air = STEPS["air-before-power"]
    assert trace[air.trace_cursor].phase == "airflow"
    assert trace[air.trace_cursor].hbm_gb_online == 0
    assert trace[air.trace_cursor].fan_watts > 0
    assert air.trace_cursor < STEPS["tray-wakes-as-one"].trace_cursor


def test_the_longest_stage_gets_a_beat_that_lights_gpus_and_supernics():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["tray-wakes-as-one"]
    assert longest == step.trace_cursor
    assert trace[longest].hbm_gb_online == 2160
    assert set(step.region_ids) == GPUS | NICS


def test_per_gpu_sets_are_lit_whole():
    for step in TOUR.steps:
        for group in (GPUS, NICS, PORTS):
            lit = group & set(step.region_ids)
            assert not lit or lit == group, step.id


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
    assert base["tour"]["steps"][0]["id"] == "ten-units-of-air"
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


def test_illustrative_power_figures_are_labelled_in_the_narration():
    """Wherever the standard narration quotes a kW or W figure for the
    server or its fans, it says the figure is illustrative."""
    client = TestClient(api)
    body = client.get("/api/tour?level=3").json()
    for s in body["tour"]["steps"]:
        text = s["script"]
        if " kW of it fans" in text or "about 400 W" in text or "about 8.4 kW" in text:
            assert "illustrative" in text, s["id"]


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


def test_the_answer_is_the_slot_count_the_trace_computes():
    """The correct choice says no slot is used, and the pinned step reads 0."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert right.text.startswith("None of the slots")
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "PCIe slots used for GPU networking reads 0" in state.description
    assert "PCIe slots used for GPU networking reads 0" in q.explanation
    assert not (set(STEPS[SIGNATURE_STEP_ID].region_ids) & SLOTS)
