"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the PowerEdge R7725's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import DIMM_GB, DIMM_MODULE_GB, DIMM_SLOTS, TOTAL_GB, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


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


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_is_the_enumeration_step():
    """The narration and the trace make the same claim at the same moment:
    memory online passes what the 24 slots hold, on the step where the CXL
    cards first light — and one step earlier it had not."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "enumerate"
    assert state.label == "Firmware finds memory outside the slots"
    assert state.memory_online_gb == TOTAL_GB > DIMM_GB
    assert trace[i - 1].memory_online_gb == DIMM_GB == DIMM_SLOTS * DIMM_MODULE_GB
    assert "cxl-cards" in state.active_regions
    assert "cxl-cards" not in trace[i - 1].active_regions
    assert state.application_changes == 0


def test_the_signature_step_frames_the_cards_the_link_and_the_full_slots():
    step = STEPS[SIGNATURE_STEP_ID]
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    lit = {kinds[r] for r in step.region_ids}
    assert {"cxlmemory", "cxllink", "dimm"} <= lit
    assert "numanode" not in lit, "the OS has not booted yet"
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in ("cxl-cards", "cxl-link"):
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["sorting-hot-from-cold"]
    assert longest == step.trace_cursor
    assert trace[longest].phase == "tier"
    assert {"cxl-cards", "cxl-link", "dimms-cpu1", "dimms-cpu2"} <= set(step.region_ids)


def test_the_node_beat_is_boot_and_reveals_the_os_view():
    trace = simulate()
    step = STEPS["a-node-with-no-processors"]
    assert trace[step.trace_cursor].phase == "boot"
    assert trace[step.trace_cursor].cpuless_nodes == 1
    assert "numa-node-2" in step.region_ids
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_spill_beat_is_the_spill():
    trace = simulate()
    step = STEPS["the-spill"]
    state = trace[step.trace_cursor]
    assert state.phase == "spill" and state.resident_cxl_gb > 0
    assert state.swapped_to_disk_gb == 0


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), f"{step.id}: levels {sorted(variants)}"
        assert len(variants[1]) > len(variants[5]), step.id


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


def test_dells_latency_figure_is_labelled_as_dells():
    """The 300 ns bound is Dell's; a beat that quotes it says whose it is."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if "300 ns" in s["script"]:
                assert "Dell" in s["script"], (level, s["id"])


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "a-server-with-every-slot-full"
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


def test_memory_endpoint_serves_the_trace():
    client = TestClient(api)
    body = client.get("/api/memory?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert all(s["applicationChanges"] == 0 for s in body["trace"])
    assert all(s["swappedToDiskGb"] == 0 for s in body["trace"])


# --- The question (spec 29) -------------------------------------------------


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


def test_the_correct_choice_is_the_total_the_enumeration_step_reaches():
    """The correct choice quotes the engine's total, and the pinned step is
    the one where memory online first passes what the slots hold."""
    q = _asking().question
    correct = next(c for c in q.choices if c.correct)
    assert f"{TOTAL_GB:,} GB" in correct.text
    trace = simulate()
    cursor = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[cursor].memory_online_gb == TOTAL_GB > DIMM_GB
    assert trace[cursor - 1].memory_online_gb == DIMM_GB
    assert "no new channel" in correct.text and "no new channel" in trace[cursor].description
