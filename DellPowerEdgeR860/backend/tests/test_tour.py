"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the R860's."""

from __future__ import annotations

import pathlib
import re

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
    assert steps[-1].layer_reveal == 0
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_low_line_feed():
    """The narration and the trace say the same thing at the same moment: the
    build runs on two supplies, and one alone is 888 W short."""
    trace = simulate()
    assert SIGNATURE_STEP_ID == "redundancy-lost-at-the-wall"
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "low-line"
    assert state.label == "The same build on a 100 to 120 V feed: redundancy is lost"
    assert not state.redundant_at_this_voltage and state.shortfall_watts == 0
    assert (state.single_supply_watts, state.offered_watts, state.headroom_watts) == (1400, 2800, -888)
    script = STEPS[SIGNATURE_STEP_ID].script
    for quoted in ("1,400 W", "2,800 W", "2,288 W", "888 W"):
        assert quoted in script, quoted


def test_the_signature_step_lights_the_supplies_and_their_feeds():
    assert set(STEPS[SIGNATURE_STEP_ID].region_ids) == {"psu-1", "psu-2", "feed-1", "feed-2"}


def test_every_pull_beat_leaves_the_pulled_supply_dark():
    trace = simulate()
    pulls = [s for s in TOUR.steps if trace[s.trace_cursor].supplies_present == 1]
    assert [trace[s.trace_cursor].phase for s in pulls] == ["light-pull", "full-pull-high", "full-pull-low"]
    for s in pulls:
        assert set(s.region_ids) == {"psu-1", "feed-1"}


def test_no_beat_lights_a_region_the_trace_has_dark():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_every_wattage_in_a_script_is_one_the_model_has():
    """Every number of watts a script quotes, at every authored level."""
    from app.supplies import SUPPLIES

    known = {v for s in SUPPLIES.values() for v in (s.rated_w, s.low_line_w, s.peak_low_w) if v}
    known |= {185, 350, 2800}
    for s in simulate():
        known |= {s.build_watts, s.sourced_watts, s.estimated_watts, s.per_supply_watts,
                  s.spare_watts, abs(s.headroom_watts), s.shortfall_watts}
    reg = registry()
    for step in TOUR.steps:
        for level, text in reg[step.script].items():
            for n in re.findall(r"(?<![\d,.])(\d[\d,]*) (?:W\b|watts?\b)", text):
                assert int(n.replace(",", "")) in known, (step.id, level, n)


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
    assert base["tour"]["steps"][0]["id"] == "two-supplies-one-box"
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


def test_no_script_states_a_price():
    client = TestClient(api)
    for level in (1, 3, 5):
        for s in client.get(f"/api/tour?level={level}").json()["tour"]["steps"]:
            assert "$" not in s["script"], s["id"]


# --- the question before the signature step (spec 29) ----------------------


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
    """It runs on two supplies, and one alone cannot carry it."""
    phrase = "can no longer carry it"
    q = _asking().question
    (right,) = [c for c in q.choices if c.correct]
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.offered_watts >= state.demand_watts > state.single_supply_watts
    assert phrase in right.text and phrase in q.explanation
    assert all(phrase not in c.text for c in q.choices if not c.correct)
