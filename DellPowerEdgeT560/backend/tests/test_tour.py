"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the T560's."""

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


def test_the_signature_step_pins_office_hours_with_nothing_asked_of_the_building():
    """The narration and the trace say the same thing at the same moment:
    the long working stage, beside a person, with the count at zero."""
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "work"
    assert state.label == (
        "Office hours: working beside a person, nothing asked of the building"
    )
    assert state.data_hall_requirements == 0 and state.requirements == []
    assert state.acoustic_category == 1 and state.sound_bels == 4.4
    assert state.wall_amps == 2.38
    assert state.cycle_cost == max(s.cycle_cost for s in trace)
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "4.4 bels" in script and "2.38 A" in script and "zero" in script


def test_the_signature_step_shows_the_whole_office():
    """The claim is about the server and its surroundings, so the camera
    holds the whole map and the lit set is the path of power and of air:
    the socket, the supplies, the fans, and the room on both sides."""
    step = STEPS[SIGNATURE_STEP_ID]
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert {KIND[r] for r in step.region_ids} == {"outlet", "power", "cooling", "room"}
    assert set(step.region_ids) <= set(simulate()[step.trace_cursor].active_regions)


def test_the_socket_beat_pins_the_standby_step():
    trace = simulate()
    beat = STEPS["one-wall-socket"]
    state = trace[beat.trace_cursor]
    assert state.phase == "standby"
    assert set(beat.region_ids) == set(state.active_regions)
    assert state.wall_amps == 0.11 and state.wall_watts == 13


def test_the_warm_room_beat_pins_the_louder_idle():
    trace = simulate()
    beat = STEPS["louder-doing-nothing"]
    state = trace[beat.trace_cursor]
    assert state.phase == "warm" and state.sound_bels == 5.0
    assert state.sound_bels > trace[STEPS[SIGNATURE_STEP_ID].trace_cursor].sound_bels
    assert "room-intake" in beat.region_ids
    assert {r.id for r in ANATOMY.regions if r.kind == "cooling"} <= set(beat.region_ids)


def test_the_cord_beat_lights_the_surviving_supply_only():
    trace = simulate()
    beat = STEPS["one-cord-out"]
    state = trace[beat.trace_cursor]
    assert state.phase == "cordpull" and state.supplies_carrying == 1
    assert "psu-2" in beat.region_ids and "psu-1" not in beat.region_ids


def test_the_tour_ends_on_the_counter_case():
    """The last beat says what the count depends on: Dell's own description
    of the server, and the loud build."""
    last = TOUR.steps[-1]
    assert last.trace_cursor == len(simulate()) - 1
    assert "attended data center" in last.script
    assert "8.6 bels" in last.script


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
    assert all(
        layers[r.id] == 0 for r in ANATOMY.regions if r.kind in {"room", "outlet"}
    )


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
    assert base["tour"]["steps"][0]["id"] == "a-server-beside-a-desk"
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


def test_illustrative_wattages_are_labelled():
    """Whenever the narration quotes a wattage that is the twin's own, it
    says the figure is illustrative, at every authored level. Dell's supply
    ratings (600 W, 1,400 W, 2,400 W, 125 W) are sourced and exempt."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if any(tok in text for tok in ("13 W", "night light")):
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
    """The correct choice is the pinned trace step's verdict: all four tests pass and the count of data-hall requirements is zero."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    state = simulate()[signature.trace_cursor]
    pinned = f"{state.label} {state.description}".lower()
    for phrase in ['the count is zero']:
        assert phrase in right.text.lower(), phrase
        assert phrase in pinned, phrase
    for phrase in ['4.4 bels', '2.38 a']:
        assert phrase in q.explanation.lower(), phrase
        assert phrase in pinned, phrase
    for wrong in (c for c in q.choices if not c.correct):
        assert wrong.text != right.text
