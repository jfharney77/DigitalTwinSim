"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the XR9700's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.models import HEAT_KINDS
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
HEAT = {r.id for r in ANATOMY.regions if r.kind in HEAT_KINDS}
WAY_OUT = {"coldplate", "pump", "exchanger", "outside-air"}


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


def test_the_signature_id_is_the_assigned_one():
    assert SIGNATURE_STEP_ID == "sealed-against-the-weather"


def test_six_to_nine_beats_exterior_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_working_day():
    """The narration and the trace make the same claim at the same moment
    (compared by label): every watt out through the shell, no outside air
    through the box."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.phase == "load"
    assert state.label == "A working day: every watt leaves through the sealed shell"
    assert state.shell_watts == state.inside_watts > 0
    assert state.outside_air_through_enclosure_cfm == 0 and state.vented_watts == 0


def test_the_signature_step_lights_the_seal_and_the_way_out():
    """The enclosure, the whole heat path and the outside air are lit, the
    camera shows the whole map, and what the tour lights is what the trace
    lights (bar the cable entries)."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    lit = set(step.region_ids)
    assert {"enclosure"} | WAY_OUT <= lit
    assert lit <= set(trace[step.trace_cursor].active_regions)
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_cold_start_beats_come_in_order():
    """Supervisor, then heater with the pump off, then the loop."""
    trace = simulate()
    cold, warm, loop = (STEPS[i] for i in ("forty-below", "warm-before-work", "the-loop-starts"))
    assert cold.trace_cursor < warm.trace_cursor < loop.trace_cursor
    assert trace[cold.trace_cursor].phase == "standby"
    warm_state = trace[warm.trace_cursor]
    assert warm_state.phase == "preheat"
    assert warm_state.heater_watts > 0 and warm_state.pump_percent == 0
    assert "heater" in warm.region_ids and "pump" not in warm.region_ids
    assert trace[loop.trace_cursor].pump_percent > 0
    assert WAY_OUT <= set(loop.region_ids)


def test_the_longest_stage_gets_a_beat_and_it_is_the_cost():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    beat = STEPS["the-weather-is-the-only-sink"]
    assert longest == beat.trace_cursor
    state = trace[beat.trace_cursor]
    assert state.phase == "hotday"
    assert state.headroom_c == min(s.headroom_c for s in trace if s.pump_percent > 0)
    assert "outside-air" in beat.region_ids
    ids = list(STEPS)
    assert ids.index(beat.id) == ids.index(SIGNATURE_STEP_ID) + 1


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
    assert base["tour"]["steps"][0]["id"] == "a-box-with-no-way-in"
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


def test_the_status_is_stated_at_both_ends_of_the_tour():
    """Announced, shipment unconfirmed: the first and last beats say so at
    every authored level."""
    client = TestClient(api)
    for level in (1, 3, 5):
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        for s in (steps[0], steps[-1]):
            text = s["script"].lower()
            assert "confirm" in text, (level, s["id"])


# --- the question before the signature beat (spec 29) -------------------------

def _asking():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1, [s.id for s in asking]
    return asking[0]


def test_the_question_sits_on_the_beat_before_the_signature_step():
    """So the signature beat is the answer the reader just committed to."""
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


def test_the_answer_is_the_claim_the_signature_step_makes():
    """The correct choice says, at every level, what the trace step pinned by
    the signature beat says; no wrong choice does."""
    from app.engine import simulate as _simulate

    reg = registry()
    q = _asking().question
    keywords = ['no outside air', 'zero outside air']
    right = next(c for c in q.choices if c.correct)
    for text in reg[right.text].values():
        assert any(k in text.lower() for k in keywords), text
    for wrong in (c for c in q.choices if not c.correct):
        for text in reg[wrong.text].values():
            assert not any(k in text.lower() for k in keywords), text
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    pinned = _simulate()[signature.trace_cursor]
    assert "the outside air through the enclosure is zero" in pinned.description
