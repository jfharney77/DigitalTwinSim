"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the speakerphone's."""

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
BOXES = {r.id: r for r in ANATOMY.regions}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY,
        simulate(),
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
        photo_regions=app.tour.PHOTO_REGIONS,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_seated_step():
    """Narration and trace agree at the same moment: four seats inside
    Dell's pickup range, none inside the room's critical distance."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "seated"
    assert trace[i].label == "Four people sit down: all in range, none close enough"
    assert trace[i].label == STEPS[SIGNATURE_STEP_ID].title
    assert (trace[i].seats_inside_pickup_range, trace[i].seats_inside_critical_distance) == (4, 0)
    assert trace[i - 1].seats_total == 0


def test_the_signature_step_frames_the_room_and_the_microphones():
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("talkers", "walls", "mics"):
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(step.region_ids) == {"talkers", "walls", "mics"}
    assert set(simulate()[step.trace_cursor].flow_regions) == set(step.region_ids)


def test_the_signature_script_states_both_counts_and_whose_each_figure_is():
    client = TestClient(api)
    for level in LEVELS:
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        text = next(s["script"] for s in steps if s["id"] == SIGNATURE_STEP_ID)
        assert ("4 of 4" in text and "0 of 4" in text) or ("4/4" in text and "0/4" in text), level
        assert "Dell" in text and "twin's" in text, level


def test_the_longest_stage_gets_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_lit_regions_are_lit_in_the_trace_at_that_step():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_every_beat_is_pinned_to_its_own_trace_step():
    assert [s.trace_cursor for s in TOUR.steps] == list(range(len(simulate())))
    assert simulate()[STEPS["the-far-end-hears-itself"].trace_cursor].far_end_talking
    assert simulate()[STEPS["talking-over-each-other"].trace_cursor].double_talk_clipped_ms > 0
    assert simulate()[STEPS["move-the-puck"].trace_cursor].worst_seat_m == 1.5
    assert simulate()[STEPS["a-day-on-half-a-charge"].trace_cursor].battery_pct == 50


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
    assert base["tour"]["steps"][0]["id"] == "a-puck-drawn-with-its-room"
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
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = BOXES[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_any_beat_that_states_a_decibel_says_whose_estimate_it_is():
    """At every level, a beat that quotes a room figure says it is an
    estimate or the twin's."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if "dB" in text or "decibel" in text or " ms" in text:
                assert "estimate" in text or "twin" in text or "assum" in text, (level, s["id"])


def test_no_beat_states_a_price():
    client = TestClient(api)
    for level in LEVELS:
        for s in client.get(f"/api/tour?level={level}").json()["tour"]["steps"]:
            assert "$" not in s["script"], (level, s["id"])


def test_meeting_endpoint_serves_the_counts_the_ledger_and_the_figures():
    client = TestClient(api)
    body = client.get("/api/meeting?level=1").json()
    state = body["trace"][2]
    for key in ("seatsInsidePickupRange", "seatsInsideCriticalDistance", "seatsTotal", "criticalDistanceM",
                "pickupRangeM", "worstSeatM", "worstDrrDb", "pairedDevices", "connectedDevices",
                "farEndTalking", "aecTailMs", "residualEchoDb", "residualEchoLongDb", "doubleTalkClippedMs",
                "callHours", "ratedWh", "batteryWh", "usedWh", "batteryPct", "charging", "roomId", "puckX",
                "puckY", "seats", "flowRegions", "elapsedMin", "cycleCost", "activeRegions"):
        assert key in state, key
    assert (state["phase"], state["seatsInsidePickupRange"], state["seatsInsideCriticalDistance"]) == ("seated", 4, 0)
    assert set(state["seats"][0]) == {"id", "label", "x", "y", "distanceM", "drrDb", "alconsPct", "inPickupRange",
                                      "insideCriticalDistance"}
    assert {f["basis"] for f in body["figures"]} == {"dell", "derived", "assumed"}
    assert "2026-12-19" in body["figuresNote"] and "no echo-canceller filter length" in body["figuresNote"]
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/meeting?level=9").status_code == 422


def test_the_tour_carries_no_photographs():
    """None are licensed. (The template's test that a step shows a photo only
    of something it lights was deleted with the template's photographs.)"""
    assert TOUR_RESPONSE.tour.photos == []
    assert app.tour.PHOTO_REGIONS == {}
    assert all(s.photo_id is None for s in TOUR.steps)


# --- the question (spec 29) -------------------------------------------------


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
    """The correct choice is the room's echo; the trace's seated step has
    the 2.5 m seat below 0 dB, and the explanation says which part is
    Dell's and which the twin's."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "echo" in right.text
    at = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    far = max(at.seats, key=lambda x: x.distance_m)
    assert far.distance_m == 2.5 and far.in_pickup_range and far.drr_db < 0
    assert f"{-far.drr_db:.1f} dB" in q.explanation and "0.59 m" in q.explanation
    assert "Dell's" in q.explanation and "twin's estimate" in q.explanation
