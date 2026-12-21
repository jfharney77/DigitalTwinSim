"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the desk's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app import load
from app.anatomy import ANATOMY
from app.engine import KB_PATH, MOUSE_PATH, figures, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
BOXES = {r.id: r for r in ANATOMY.regions}
TRACE = simulate()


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


def test_the_signature_id_is_the_one_registered():
    assert SIGNATURE_STEP_ID == "awake-hours-not-keystrokes"


def test_the_signature_step_pins_the_working_day():
    """Narration and trace agree at the same moment: eight hours awake and
    10,000 keystrokes, with the keystrokes under 3% of what was drawn."""
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert TRACE[i].phase == "workday"
    assert TRACE[i].label == "A working day: eight hours awake, 10,000 keystrokes"
    assert TRACE[i].kb_keystroke_share < 0.03
    assert TRACE[i].kb_awake_mah > 35 * TRACE[i].kb_keystroke_mah
    script = STEPS[SIGNATURE_STEP_ID].script
    assert f"{TRACE[i].kb_awake_mah:.2f} mAh" in script
    assert f"{TRACE[i].kb_keystroke_mah:.3f} mAh" in script
    assert f"{100 * TRACE[i].kb_keystroke_share:.1f}%" in script
    assert "45,000 keystrokes" in script
    assert "time awake, not by work done" in script
    assert f"{load.keyboard_months(keystrokes=20_000):.1f} months" in script


def test_the_signature_step_frames_the_keyboards_row():
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in KB_PATH:
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(KB_PATH) == set(step.region_ids)
    assert set(step.region_ids) <= set(TRACE[step.trace_cursor].flow_regions)


def test_the_longest_stage_gets_the_signature_beat():
    longest = max(range(len(TRACE)), key=lambda i: TRACE[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert max(TOUR.steps, key=lambda s: s.duration_ms).id == SIGNATURE_STEP_ID


def test_the_counter_beat_is_the_same_day_read_for_the_mouse():
    """The beat that answers the signature: the same eight hours, and the
    device whose bill does follow the work done on it."""
    step = STEPS["the-mouse-pays-for-movement"]
    s = TRACE[step.trace_cursor]
    assert step.trace_cursor == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert set(step.region_ids) == set(MOUSE_PATH)
    ids = list(STEPS)
    assert ids.index(step.id) == ids.index(SIGNATURE_STEP_ID) + 1
    used = s.mouse_capacity_mah - s.mouse_remaining_mah
    assert f"{used:.2f}" in step.script and "more than twice" in step.script
    assert used > 2 * (s.kb_capacity_mah - s.kb_remaining_mah)


def test_every_lit_region_is_lit_in_the_trace_at_that_step():
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(TRACE[step.trace_cursor].active_regions), step.id


def test_each_beat_is_pinned_to_the_phase_it_narrates():
    want = {
        "three-cells-one-claim": "unbox",
        "awake-or-asleep": "pair",
        "what-a-keystroke-costs": "pair",
        SIGNATURE_STEP_ID: "workday",
        "the-mouse-pays-for-movement": "workday",
        "asleep-is-cheap": "weekend",
        "the-mouse-runs-out-first": "mouse-low",
        "one-figure-two-devices": "keyboard-low",
    }
    assert {s.id: TRACE[s.trace_cursor].phase for s in TOUR.steps} == want


def test_the_scripts_quote_the_traces_numbers():
    fig = figures()
    assert f"{fig.kb_implied_ua:.1f} µA" in STEPS["three-cells-one-claim"].script
    assert f"{fig.mouse_implied_ua:.1f} µA" in STEPS["three-cells-one-claim"].script
    assert "12 µC" in STEPS["what-a-keystroke-costs"].script
    assert f"{load.boost_factor():.2f} mAh" in STEPS["the-mouse-pays-for-movement"].script
    assert f"{load.keyboard_months(active_days=7, typing_days=5):.1f} months" in STEPS["asleep-is-cheap"].script
    assert f"Month {TRACE[7].month:.1f}" in STEPS["the-mouse-runs-out-first"].script
    assert f"{TRACE[7].kb_remaining_pct:.0f}%" in STEPS["the-mouse-runs-out-first"].script
    assert f"Month {TRACE[8].month:.1f}" in STEPS["one-figure-two-devices"].script
    assert f"{load.keyboard_awake_h_for():.1f} hours" in STEPS["one-figure-two-devices"].script


def test_figures_are_called_estimates_wherever_the_tour_states_them():
    client = TestClient(api)
    for level in LEVELS:
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        for i in (0, 3, 4, 6, 7):
            assert "estimate" in steps[i]["script"].lower(), (level, steps[i]["id"])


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
    assert base["tour"]["steps"][0]["id"] == "three-cells-one-claim"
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


def test_week_endpoint_serves_the_counters_and_the_figures():
    client = TestClient(api)
    body = client.get("/api/week?level=1").json()
    state = body["trace"][2]
    for key in ("kbMode", "mouseMode", "day", "month", "kbCapacityMah", "kbAwakeMah",
                "kbAsleepMah", "kbKeystrokeMah", "kbRemainingMah", "kbRemainingPct",
                "kbKeystrokeShare", "kbAverageUa", "kbMonthsLeft", "mouseCapacityMah",
                "mouseMovingMah", "mouseIdleMah", "mouseAsleepMah", "mouseBoostLossMah",
                "mouseRemainingMah", "mouseRemainingPct", "mouseAverageUa", "mouseMonthsLeft",
                "mouseCellNumber", "unaccountedMah", "elapsedMs", "cycleCost",
                "activeRegions", "flowRegions"):
        assert key in state, key
    assert state["phase"] == "workday" and state["kbMode"] == "awake"
    assert set(body["figures"]) == {
        "claimMonths", "daysPerMonth", "kbCells", "mouseCells", "kbCapacityMah",
        "mouseCapacityMah", "kbPackV", "mouseCellV", "kbAwakeUa", "sleepUa", "qKeyUc",
        "mouseMoveUa", "mouseIdleUa", "railV", "boostEta", "awakeH", "keystrokes", "moveH",
        "activeDays", "kbMonths", "mouseMonths", "kbImpliedUa", "mouseImpliedUa",
        "keystrokeShareOfBattery", "keystrokesPerAwakeHour",
    }
    assert body["introTitle"] and body["intro"]
    assert "estimates" in body["estimateNote"] and body["averageNote"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/week?level=9").status_code == 422


def test_the_tour_carries_no_photographs():
    """None are licensed."""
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
    """The correct choice is the hours awake; the trace shows exactly that at
    the step the signature beat pins, and the explanation says the figure
    rests on the twin's estimates."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "hours awake" in right.text
    at = TRACE[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert at.kb_awake_mah > at.kb_keystroke_mah + at.kb_asleep_mah
    asked = TRACE[_asking().trace_cursor]
    assert asked.phase == "pair"
    assert "twin's estimates" in q.explanation
    assert "Dell" in q.explanation
    assert "45,000" in q.explanation
