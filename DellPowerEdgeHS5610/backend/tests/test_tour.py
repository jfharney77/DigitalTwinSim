"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the PowerEdge HS5610's."""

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


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID, module=app.tour, public_dir=PUBLIC,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_has_its_name():
    assert SIGNATURE_STEP_ID == "serviced-from-the-cold-aisle"


def test_the_signature_step_is_the_trace_step_making_the_same_claim():
    """Power back after the swap: rear-I/O makes its third entry, the
    cold-aisle build made none for the repair."""
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.label == "Power back: blind-mated, or a third walk round the back"
    assert state.rear.tech_location == "hot" and state.rear.hot_aisle_entries == 3
    assert state.cold.tech_location == "cold" and state.cold.hot_aisle_entries == 1
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "third" in script and "41.6" in script
    assert f"{state.hot_aisle_floor_c:.1f}" == "41.6"


def test_the_longest_stage_is_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert STEPS[SIGNATURE_STEP_ID].duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_step_3_beat_is_the_cold_aisle_builds_hot_aisle_step():
    step = STEPS["first-power-round-the-back"]
    state = simulate()[step.trace_cursor]
    assert state.cold.tech_location == "hot" and state.cold.dell_documented
    assert "Go around to the hot aisle and plug in the PSUs" in step.script


def test_aisle_beats_light_the_aisles_the_trace_lights():
    trace = simulate()
    for step in TOUR.steps:
        if step.trace_cursor is None or not step.region_ids:
            continue
        state = trace[step.trace_cursor]
        for aisle in ("hot-aisle", "cold-aisle"):
            if aisle in step.region_ids and step.id != "what-the-hot-aisle-is":
                assert aisle in state.active_regions, (step.id, aisle)


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert steps[0].layer_reveal == 0 and steps[-1].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values()) == 1


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, step.id
        assert {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id


def _asking():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1
    return asking[0]


def test_the_question_sits_on_the_beat_before_the_signature_step():
    ids = [s.id for s in TOUR.steps]
    assert ids.index(_asking().id) == ids.index(SIGNATURE_STEP_ID) - 1


def test_the_correct_choice_is_the_step_the_trace_puts_in_the_hot_aisle():
    q = _asking().question
    correct = next(c for c in q.choices if c.correct)
    assert "step 3" in correct.text
    hot = [s for s in simulate() if s.cold.tech_location == "hot"]
    assert [s.phase for s in hot] == ["install"]


def test_the_question_is_authored_at_one_three_and_five():
    reg = registry()
    q = _asking().question
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        variants = reg.get(text)
        assert variants is not None and {1, 3, 5} <= set(variants), text
        assert len(variants[1]) > len(variants[5]), text


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "two-aisles"
    assert set(base["layers"]) == {r.id for r in ANATOMY.regions}
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]


def test_service_and_check_endpoints():
    client = TestClient(api)
    body = client.get("/api/service?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert round(body["balance"]["exhaustC"], 1) == 41.6
    assert [c["allowed"] for c in body["checks"]] == [True, False, False, True]
    numbers = lambda b: [{k: v for k, v in s.items() if k not in ("description", "label")} for s in b["trace"]]  # noqa: E731
    assert numbers(body) == numbers(client.get("/api/service?level=5").json())
    r = client.get("/api/check?build=cold-aisle&cma=true").json()
    assert r["allowed"] is False and "CMAs" in r["reason"]
    assert client.get("/api/check?build=cold-aisle&rearCable=true").json()["allowed"] is False
    assert client.get("/api/check?build=nope").status_code == 404
