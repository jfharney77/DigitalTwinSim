"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the GeForce RTX 5090's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import FITTED_SENSE, SENSE_STATES, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
SENSE = SENSE_STATES[FITTED_SENSE]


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


def test_the_signature_id_is_the_one_the_course_links():
    assert SIGNATURE_STEP_ID == "sense-pins-set-the-limit"


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_is_the_sense_step():
    """The narration and the trace make the same claim at the same moment:
    the sense pins are read, the limit is set, and the connector has not yet
    carried anything."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "sense"
    assert state.label == "The sense pins are read — the limit exists before the load"
    assert state.sense_pins_read and not trace[i - 1].sense_pins_read
    assert state.sensed_limit_watts == SENSE.sustained_w
    assert state.active_limit_watts == SENSE.initial_w
    assert state.connector_watts == 0
    assert all(s.connector_watts == 0 for s in trace[: i + 1])
    assert state.watts_drawn_above_sensed_limit == 0


def test_the_signature_script_quotes_the_engines_numbers():
    """Every limit the signature beat speaks is one the engine holds."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == SIGNATURE_STEP_ID]
        assert str(SENSE.sustained_w) in script, level
        assert str(SENSE.initial_w) in script, level
    standard = STEPS[SIGNATURE_STEP_ID].script
    for s in SENSE_STATES.values():
        if 0 < s.sustained_w < SENSE.sustained_w:
            assert str(s.sustained_w) in standard, s.id


def test_the_signature_step_frames_the_sense_pins_and_the_logic_that_reads_them():
    step = STEPS[SIGNATURE_STEP_ID]
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    lit = {kinds[r] for r in step.region_ids}
    assert {"sense", "controller", "cable"} <= lit
    assert "powerpin" not in lit and "merge" not in lit, "no load yet"
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_longest_stage_gets_a_beat_and_it_is_the_honest_one():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["six-pins-one-measurement"]
    assert longest == step.trace_cursor
    assert trace[longest].phase == "sustained"
    assert "input-plane" in step.region_ids
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == step.id]
        assert "9.2" in script, level


def test_the_cable_beat_comes_before_any_power():
    trace = simulate()
    step = STEPS["one-plug-sixteen-pins"]
    assert trace[step.trace_cursor].phase == "cabled"
    assert trace[step.trace_cursor].card_watts == 0
    assert {"cable", "sense0", "sense1"} <= set(step.region_ids)


def test_the_load_beats_are_the_ramp_and_full_power():
    trace = simulate()
    assert trace[STEPS["the-connector-takes-the-load"].trace_cursor].phase == "ramp"
    full = trace[STEPS["full-power-under-the-limit"].trace_cursor]
    assert full.phase == "full"
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        (script,) = [
            s["script"] for s in body["tour"]["steps"]
            if s["id"] == "full-power-under-the-limit"
        ]
        assert str(full.connector_watts) in script, level
        assert str(full.headroom_watts) in script, level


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


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "a-card-drawn-by-its-power"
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


def test_power_endpoint_serves_the_trace_and_both_tables():
    client = TestClient(api)
    body = client.get("/api/power?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert all(s["wattsDrawnAboveSensedLimit"] == 0 for s in body["trace"])
    assert {"slotWatts", "connectorWatts", "cardWatts", "sensePinsRead",
            "senseCode", "sensedLimitWatts", "activeLimitWatts", "headroomWatts",
            "connectorAmps", "evenSharePinAmps", "pinRatingAmps", "pinMargin",
            "pinsMonitoredIndividually", "regulatorLossWatts"} <= set(body["trace"][0])
    assert [r["fitted"] for r in body["senseTable"]].count(True) == 1
    assert {"senseCode", "sustainedLimitWatts", "initialLimitWatts",
            "ignoredAboveLimitWatts"} <= set(body["senseTable"][0])
    assert any(r["pinsOverRating"] > 0 for r in body["sharing"])
    assert {"pinAmps", "maxPinAmps", "aboveSensedLimitWatts",
            "visibleToTheCard"} <= set(body["sharing"][0])
