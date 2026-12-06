"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the T160's."""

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
KIND = {r.id: r.kind for r in ANATOMY.regions}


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


def test_the_signature_step_is_named_as_the_spec_names_it():
    assert SIGNATURE_STEP_ID == "no-second-anything"


def test_the_signature_step_pins_the_supply_failure_with_the_server_down():
    """The narration and the trace say the same thing at the same moment:
    the one supply has failed, there is no second, and the server is down."""
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "psufail"
    assert state.label == (
        "The power supply fails: there is no second one, and the server is down"
    )
    assert state.server_state == "down" and state.wall_watts == 0
    assert "power supply" in state.exposed
    script = STEPS[SIGNATURE_STEP_ID].script
    pinned = f"{state.label} {state.description}"
    for phrase in ("one AC cabled power supply unit", "server is down", "iDRAC9", "mirror"):
        assert phrase in script, phrase
        assert phrase in pinned, phrase
    assert "no redundant option" in script and "no redundant arrangement" in pinned


def test_the_signature_step_shows_the_whole_map_with_only_the_socket_lit():
    """The picture is the claim: the wall is live and nothing behind it is."""
    step = STEPS[SIGNATURE_STEP_ID]
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert step.region_ids == ["wall-outlet"]
    assert step.region_ids == simulate()[step.trace_cursor].active_regions


def test_the_cord_beat_pins_the_standby_step():
    trace = simulate()
    beat = STEPS["one-cord-one-supply"]
    state = trace[beat.trace_cursor]
    assert state.phase == "standby"
    assert set(beat.region_ids) == set(state.active_regions)
    assert state.wall_watts == 7 and "7 W" in beat.script
    assert not state.efficiency_published


def test_the_closet_beat_pins_the_step_that_is_out_of_spec():
    trace = simulate()
    beat = STEPS["the-closet-afternoon"]
    state = trace[beat.trace_cursor]
    assert state.phase == "closet" and not state.in_spec
    assert state.ambient_headroom_c == -3 and "minus 3 °C" in beat.script
    assert "38 °C" in beat.script and state.room_temp_c == 38


def test_the_repair_beat_pins_twenty_four_hours():
    trace = simulate()
    beat = STEPS["a-day-for-one-part"]
    state = trace[beat.trace_cursor]
    assert state.phase == "repaired" and state.downtime_hours == 24.0
    assert "24 hours" in beat.script and "one hour" in beat.script
    assert state.exposed_single_points == 2


def test_the_drive_beat_lights_the_surviving_drive_only():
    trace = simulate()
    beat = STEPS["the-drive-that-had-a-spare"]
    state = trace[beat.trace_cursor]
    assert state.phase == "drivefail" and state.server_state == "running"
    assert state.exposed_single_points == 3
    assert "drive-1" in beat.region_ids and "drive-2" not in beat.region_ids


def test_the_tour_ends_on_the_years_ledger_and_the_contrast():
    """The last beat adds the year up and names the design that differs."""
    last = TOUR.steps[-1]
    state = simulate()[-1]
    assert last.trace_cursor == len(simulate()) - 1
    assert "24.5 hours" in last.script and state.downtime_hours == 24.5
    assert "T560" in last.script
    assert "counter at two" in last.script and state.exposed_single_points == 2


def test_every_beat_lights_only_what_the_trace_has_lit():
    """A beat may light a subset of its trace step's regions, never more."""
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_the_deepest_layer_is_the_board():
    layers = layer_map(ANATOMY)
    deepest = max(layers.values())
    assert {rid for rid, layer in layers.items() if layer == deepest} == {
        r.id for r in ANATOMY.regions if r.kind in {"cpu", "memory"}
    }
    # The room and the socket are seen before anything is opened.
    assert {rid for rid, layer in layers.items() if layer == 0} == {
        r.id for r in ANATOMY.regions if r.kind in {"room", "outlet"}
    }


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
    assert base["tour"]["steps"][0]["id"] == "one-of-everything"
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


def test_illustrative_figures_are_labelled():
    """Whenever the narration quotes a wattage, an hour count or a
    temperature that is the twin's own, it says the figure is illustrative,
    at every authored level. Dell's ratings and limits are exempt."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if any(tok in text for tok in ("7 W", "7 watts", "100 W", "100 watts", "38 °C", "24 h", "0.5 h", "half hour", "half an hour")):
                assert "illustrative" in text, (level, s["id"])


# --- the question before the signature beat (spec 29) -------------------------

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


def test_the_correct_choice_is_what_the_signature_trace_step_shows():
    """The correct choice is the pinned trace step's verdict: the server is down, because there is no second supply."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    state = simulate()[signature.trace_cursor]
    assert state.server_state == "down"
    pinned = f"{state.label} {state.description}".lower()
    for phrase in ['the server is down', 'no second one']:
        assert phrase in right.text.lower(), phrase
        assert phrase in pinned, phrase
    for phrase in ['one ac cabled power supply unit', 'idrac9']:
        assert phrase in q.explanation.lower(), phrase
        assert phrase in pinned, phrase
    for wrong in (c for c in q.choices if not c.correct):
        assert wrong.text != right.text
    # The two wrong choices are the two things a reader might hope for, and
    # the trace step rules out both.
    assert "idrac" not in state.active_regions and "psu" not in state.active_regions
