"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Pro Precision 9 T2's."""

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


def test_the_signature_step_is_the_refused_step():
    """The narration and the trace make the same claim at the same moment: a
    second 600 W card sums past the largest supply, on paper only."""
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "second-600"
    assert state.label == "A second 600 W card: 1,590 W against the 1,500 W supply"
    assert (state.paper_dc_watts, state.paper_over_watts) == (1590, 90)
    assert not state.paper_listed
    assert state.over_budget_watts == 0 and state.cards_600w == 1


def test_the_signature_script_quotes_the_engines_numbers():
    """Every figure the signature beat speaks is one the engine computes."""
    from app.budget import rest_room

    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    room = rest_room("xeon-658x", ("rtx-pro-6000",) * 2)
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == SIGNATURE_STEP_ID]
        for number in (state.paper_dc_watts, state.psu_rating_watts, state.psu_rating_watts - room):
            assert f"{number:,}" in script, (level, number)
        assert str(state.paper_over_watts) in script, level
        assert f"{room} " in script, level


def test_the_signature_step_says_what_the_sum_does_not_prove():
    client = TestClient(api)
    for level in (1, 3):
        body = client.get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == SIGNATURE_STEP_ID]
        assert "Dell does not" in script, level
        assert "estimate" in script, level


def test_the_signature_step_frames_the_supply_the_rail_and_both_positions():
    step = STEPS[SIGNATURE_STEP_ID]
    assert {"psu", "rail-12v", "cpu", "card-a", "card-b"} <= set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["one-card-at-full-power"].trace_cursor
    assert trace[longest].phase == "render"


def test_the_pair_beats_are_the_pair_steps():
    trace = simulate()
    assert trace[STEPS["half-the-watts-twice-the-cards"].trace_cursor].phase == "dual-max-q"
    step = STEPS["the-pair-at-work"]
    assert trace[step.trace_cursor].phase == "pair-render"
    assert {"card-a", "card-b"} <= set(step.region_ids)
    for level in (1, 3, 5):
        body = TestClient(api).get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == step.id]
        assert str(trace[step.trace_cursor].dc_watts) in script, level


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


def test_the_estimate_is_labelled_wherever_a_beat_uses_it():
    """The 140 W allowance is this twin's. A beat that speaks it says so."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if s["id"] in ("one-card-at-full-power", SIGNATURE_STEP_ID) and level < 5:
                assert "estimate" in s["script"], (level, s["id"])


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "a-xeon-tower-under-the-desk"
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


def test_budget_endpoint_serves_the_trace_and_the_tables():
    client = TestClient(api)
    body = client.get("/api/budget?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert all(s["overBudgetWatts"] == 0 for s in body["trace"])
    assert {"cpuWatts", "cardAWatts", "cardBWatts", "restWatts", "dcWatts", "psuRatingWatts",
            "headroomWatts", "loadPercent", "paperDcWatts", "paperOverWatts"} <= set(body["trace"][0])
    assert [r["totalWatts"] for r in body["why"]] == [1590, 990, 990, 825, 340]
    assert len(body["menu"]) == 21 and [r["listed"] for r in body["menu"]].count(False) == 1
    assert body["menu"][-1]["smallestSupplyWatts"] is None
    assert len(body["secondCard"]) == 6
    assert body["restAllowanceWatts"] == 140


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
    """The correct choice quotes the sum and the excess the engine computes
    at the step the signature beat pins."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert f"{state.paper_dc_watts:,} W" in right.text
    assert f"{state.paper_over_watts} W over" in right.text
    for wrong in (c.text for c in q.choices if not c.correct):
        assert wrong.startswith("Yes")
    assert "1,450 W" in q.explanation and "50 W" in q.explanation
