"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the PowerEdge R670's."""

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
    assert SIGNATURE_STEP_ID == "half-the-bytes-cross"


def test_the_signature_step_is_the_trace_step_making_the_same_claim():
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.label == "Half the bytes cross between the processors"
    assert state.phase == "run-read" and state.cross_socket_percent == 50.0
    script = STEPS[SIGNATURE_STEP_ID].script
    assert f"{state.drive_ceiling_gbps:.1f}" in script
    assert f"{state.network_ceiling_gbps:.0f}" in script
    assert f"{state.cross_socket_gbps:.0f} GB/s" in script


def test_the_longest_stage_is_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert STEPS[SIGNATURE_STEP_ID].duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_lane_beats_quote_the_trace():
    trace = simulate()
    fits = trace[STEPS["it-fits"].trace_cursor]
    assert [l.demand for l in fits.loads] == [76, 60]
    assert "76" in STEPS["it-fits"].script and "60" in STEPS["it-fits"].script
    two = trace[STEPS["a-card-on-each-processor"].trace_cursor]
    assert f"{two.lanes_demand}" in STEPS["a-card-on-each-processor"].script
    assert two.cross_socket_gbps == 0 and two.placement == "aligned"
    striped = trace[STEPS["same-cards-data-striped"].trace_cursor]
    assert striped.placement == "striped" and striped.phase == "stripe-both"
    script = STEPS["same-cards-data-striped"].script
    assert f"{striped.cross_socket_gbps:.0f} of {striped.served_gbps:.0f}" in script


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


def test_the_correct_choice_is_the_share_the_signature_step_reaches():
    q = _asking().question
    correct = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.cross_socket_percent == 50.0 and "Half" in correct.text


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
    assert base["tour"]["steps"][0]["id"] == "one-unit-two-processors"
    assert set(base["layers"]) == {r.id for r in ANATOMY.regions}
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]


def test_lanes_and_order_endpoints():
    client = TestClient(api)
    body = client.get("/api/lanes?level=1").json()
    assert len(body["trace"]) == len(simulate()) and body["introTitle"]
    numbers = lambda b: [{k: v for k, v in s.items() if k not in ("description", "label")} for s in b["trace"]]  # noqa: E731
    assert numbers(body) == numbers(client.get("/api/lanes?level=5").json())
    one = client.get("/api/order?sockets=1").json()
    assert one["buildable"] is False and "slot-1" in one["darkDevices"]
    assert client.get("/api/order?riser=rc6&nics=2").json()["crossSocketGbps"] == 50
    assert client.get("/api/order?riser=rc6&nics=2&placement=aligned").json()["crossSocketGbps"] == 0
    local = client.get("/api/order?placement=local").json()
    assert local["crossSocketGbps"] == 0 and len(local["idleDrives"]) == 11
    assert client.get("/api/order?riser=rc6&nics=2&placement=local").status_code == 422
    assert client.get("/api/order?placement=nope").status_code == 404
    assert client.get("/api/order?riser=rc9").status_code == 404
    assert client.get("/api/order?riser=rc5&nics=2").status_code == 422
