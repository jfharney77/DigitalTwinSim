"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the PowerEdge R6725's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import build_order, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.matrix import cell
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


def test_the_signature_step_is_named_and_is_the_matrix_step():
    """The narration and the trace make the same claim at the same moment:
    Dell's matrix requires liquid for the picked processor, the cold plates
    appear on that step, and one step earlier there were none."""
    assert SIGNATURE_STEP_ID == "cpu-picks-the-coolant"
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "thermal-config"
    assert state.label == "Dell's matrix: this processor in this chassis requires liquid"
    assert (trace[i - 1].cold_plates, state.cold_plates) == (0, 2)
    assert "coolant-tubes" in state.active_regions
    assert "coolant-tubes" not in trace[i - 1].active_regions
    order = build_order()
    assert order.dlc_required and cell(order.cpu_model, order.chassis_id) == "D"
    for text in (STEPS[SIGNATURE_STEP_ID].script, state.description):
        assert "Require DLC" in text


def test_the_signature_step_frames_the_processors_their_coolers_and_the_tubes():
    step = STEPS[SIGNATURE_STEP_ID]
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    assert {kinds[r] for r in step.region_ids} == {"cpu", "coldplate", "coolant"}
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_cooling_layer_is_not_shown_before_the_matrix_answers():
    ids = [s.id for s in TOUR.steps]
    top = max(layer_map(ANATOMY).values())
    for step in TOUR.steps[: ids.index(SIGNATURE_STEP_ID)]:
        assert step.layer_reveal < top, step.id
        assert not {"coolant-tubes", "cooler-cpu1", "cooler-cpu2"} & set(step.region_ids), step.id


def test_the_beats_quote_the_trace_s_own_numbers():
    """The idle and full-load beats read their watts from simulate(); a
    number in the narration that the pinned step does not carry fails."""
    trace = simulate()
    for step_id in ("the-split-appears", "full-load-two-ways-out"):
        step = STEPS[step_id]
        state = trace[step.trace_cursor]
        for value in (state.system_watts, state.heat_to_liquid_watts, state.heat_to_air_watts):
            assert f"{value:,} W" in step.script, (step_id, value)
    full = trace[STEPS["full-load-two-ways-out"].trace_cursor]
    assert full.phase == "load" and full.cpu_watts == 1000
    assert f"{full.face_velocity_ms} m/s" in STEPS["full-load-two-ways-out"].script
    assert f"{full.all_air_velocity_ms} m/s" in STEPS["full-load-two-ways-out"].script
    assert trace[STEPS["the-split-appears"].trace_cursor].phase == "power-on"
    assert trace[STEPS["settled"].trace_cursor].phase == "steady"
    assert trace[STEPS["the-room-still-matters"].trace_cursor].phase == "ambient-class"


def test_illustrative_figures_are_labelled_where_the_tour_quotes_them():
    client = TestClient(api)
    for level in (1, 3):
        body = client.get(f"/api/tour?level={level}").json()
        script = next(s["script"] for s in body["tour"]["steps"] if s["id"] == "full-load-two-ways-out")
        assert "illustrative" in script, level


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


def test_no_photographs():
    assert TOUR.photos == []


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "a-thin-box"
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


def test_the_correct_choice_is_what_the_matrix_and_the_next_step_say():
    """The correct choice is the matrix cell for the default order; the wrong
    choices are real cells for other orders, so neither is a straw man."""
    from app.matrix import verdict

    q = _asking().question
    correct = [c for c in q.choices if c.correct]
    assert len(correct) == 1 and "Require DLC" in correct[0].text
    order = build_order()
    assert verdict(order.cpu_model, order.chassis_id, "A2").kind == "dlc-required"
    wrong = [c.text for c in q.choices if not c.correct]
    assert any("Standard fan" in t for t in wrong) and verdict("9015", order.chassis_id, "A2").fan == "STD"
    assert any("HPR Platinum" in t and "30 °C" in t for t in wrong)
    elsewhere = verdict(order.cpu_model, "8xe3s", "A2")
    assert (elsewhere.fan, elsewhere.max_inlet_c) == ("HPR Platinum", 30)
    cursor = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert "requires liquid" in simulate()[cursor].label
