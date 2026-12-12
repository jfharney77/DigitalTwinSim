"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the PowerEdge XR5610's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


def test_tour_invariants():
    assert_tour_invariants(TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
                           module=app.tour, public_dir=PUBLIC)


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0 and steps[-1].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_is_the_order_step_making_the_same_claim():
    assert SIGNATURE_STEP_ID == "faces-one-way-for-good"
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "order" and state.chassis_chosen and not trace[state.step - 1].chassis_chosen
    assert state.label == "Ordered front-accessed: 50 °C here, 40 °C the other way, for good"
    script = STEPS[SIGNATURE_STEP_ID].script
    assert f"{state.ceiling_c:g} °C" in script and f"{state.other_ceiling_c:g} °C" in script
    assert f"{state.orientation_cost_c:g} °C" in script
    assert "cannot be converted" in script
    assert set(STEPS[SIGNATURE_STEP_ID].region_ids) == {"gpu-1", "gpu-2"}


def test_the_longest_stage_is_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert STEPS[SIGNATURE_STEP_ID].duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_line_beat_is_the_step_at_the_line():
    state = simulate()[STEPS["warm-to-the-line"].trace_cursor]
    assert state.ambient_c == state.ceiling_c == 50.0
    assert state.parts_running_above_their_line == 0
    assert state.other_chassis_parts_above_their_line == 1


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None and {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id


def _asking():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1
    return asking[0]


def test_the_question_sits_on_the_beat_before_the_signature_step():
    ids = [s.id for s in TOUR.steps]
    assert ids.index(_asking().id) == ids.index(SIGNATURE_STEP_ID) - 1


def test_the_correct_choice_is_the_rear_ceiling_the_signature_step_reaches():
    q = _asking().question
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    correct = [c for c in q.choices if c.correct]
    assert len(correct) == 1 and f"{state.other_ceiling_c:g} °C" in correct[0].text
    assert f"{state.ceiling_c:g} °C" in q.prompt
    reg = registry()
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        assert {1, 3, 5} <= set(reg[text]), text


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "an-edge-server"
    assert set(base["layers"]) == {r.id for r in ANATOMY.regions}
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
    assert scripts[3] == [s.script for s in TOUR.steps] and scripts[1] != scripts[5]


def test_order_endpoint_serves_the_trace_and_its_tables():
    client = TestClient(api)
    body = client.get("/api/order?level=1").json()
    assert len(body["trace"]) == len(simulate())
    builds = {b["id"]: b for b in body["builds"]}
    assert builds["inference"]["orientationCostC"] == 10.0
    assert (builds["telco"]["frontC"], builds["nvme"]["rearC"]) == (45.0, 35.0)
    l4 = next(p for p in body["parts"] if p["partId"] == "nvidia-l4")
    assert (l4["frontC"], l4["rearC"], l4["inBuild"]) == (50.0, 40.0, True)
    assert any("1,700 m" in line and "40 °C" in line for line in body["altitudeCase"])
    assert any("4th Generation" in q for q in body["openQuestions"])
    numbers = lambda b: [{k: v for k, v in s.items() if k not in ("description", "label")} for s in b["trace"]]  # noqa: E731
    assert numbers(body) == numbers(client.get("/api/order?level=5").json())
