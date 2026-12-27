"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the M9825's."""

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
CPUS = {r.id for r in ANATOMY.regions if r.kind == "cpu"}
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
    (compared by label): every online core covered by both budgets, and the
    ledger closed."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.phase == "load"
    assert state.label == "Full load — every core paid for in watts and coolant"
    assert state.cores_online == state.cores_supported > 0
    assert state.it_watts <= state.shelf_capacity_watts
    assert state.liquid_watts + state.air_watts == state.it_watts > 0


def test_the_signature_step_lights_both_budgets_and_both_heat_exits():
    """The shelves (watts), every branch and the plant (coolant), and the
    rear door (air-side heat) are lit, and the camera shows all of them."""
    step = STEPS[SIGNATURE_STEP_ID]
    lit = set(step.region_ids)
    assert BRANCHES <= lit
    assert {"power-shelves", "rear-door", "supply-manifold", "return-manifold",
            "cdu", "facility-water"} <= lit
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in lit:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_budgets_come_before_the_cores_in_the_tour_too():
    trace = simulate()
    coolant, watts, cores = (STEPS[i] for i in ("coolant-budget", "watt-budget", "cores-online"))
    assert coolant.trace_cursor < watts.trace_cursor < cores.trace_cursor
    assert trace[coolant.trace_cursor].flow_lpm > 0
    assert trace[coolant.trace_cursor].cores_supported == 0
    assert trace[watts.trace_cursor].cores_supported > 0
    assert trace[watts.trace_cursor].cores_online == 0
    assert "power-shelves" in watts.region_ids


def test_the_cores_beat_pins_the_boot():
    trace = simulate()
    step = STEPS["cores-online"]
    state = trace[step.trace_cursor]
    assert state.phase == "boot" and state.cores_online == 36_864
    assert trace[step.trace_cursor - 1].cores_online == 0
    assert CPUS <= set(step.region_ids)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["memory-training"].trace_cursor


def test_processors_are_lit_as_a_set():
    for step in TOUR.steps:
        lit = CPUS & set(step.region_ids)
        assert not lit or lit == CPUS, step.id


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
    assert base["tour"]["steps"][0]["id"] == "a-rack-with-no-gpus"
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


def test_the_tour_says_the_node_count_is_assumed():
    """The 72 nodes and 36,864 cores are not Dell's figures for the M9825,
    and the first beat and the cores beat say so at every authored level."""
    client = TestClient(api)
    for level in (1, 3):
        steps = {s["id"]: s["script"] for s in client.get(f"/api/tour?level={level}").json()["tour"]["steps"]}
        assert "not published" in steps["a-rack-with-no-gpus"] or "has not said" in steps["a-rack-with-no-gpus"]
        assert "not a figure Dell has published" in steps["cores-online"] or "has not published" in steps["cores-online"]


def test_no_beat_claims_a_gpu():
    """The narration may say there are no GPUs; it never describes one in
    this rack."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"].lower()
            if "gpu" in text or "graphics" in text:
                assert any(
                    neg in text
                    for neg in ("no gpu", "without gpus", "no graphics", "has none")
                ), (level, s["id"])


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


def test_the_answer_is_the_split_the_full_load_ledger_shows():
    """The correct choice quotes the same 79 kW and 29 kW the pinned trace
    step's ledger closes on, and the trace's own numbers agree."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "79 kW" in right.text and "29 kW" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "79 kW into the cold plates plus 29 kW left in air" in state.description
    assert "73%" in state.description and "73 percent" in q.explanation
    assert "every core paid for" in state.label
