"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Pro Rugged 14's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.cold_shift import MODEL, run_cold, spare_temp
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.battery import cold
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
BOXES = {r.id: r for r in ANATOMY.regions}
BAYS = {"bay-left", "bay-right"}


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


def test_whole_laptop_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_live_pull():
    """Narration and trace agree at the same moment: the low pack is out,
    one pack is present and supplying, and nothing was interrupted."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "pull"
    assert trace[i].label == "Left pack pulled — one pack carries everything"
    assert trace[i].batteries_present == 1 and trace[i - 1].batteries_present == 2
    assert trace[i].left_bay_pack is None and trace[i].supplying_bay == "right"
    assert trace[i].power_interruptions == 0 and trace[i].unserved_wh == 0
    assert trace[i].system_watts == trace[i - 1].system_watts, "the load did not drop for the swap"


def test_the_signature_step_frames_both_bays_and_the_bus():
    """The camera holds both bays, the selector and the bus; it lights the
    supplying bay and never the open one, at the deepest layer."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in [*BAYS, "selector", "bus", "latch-left"]:
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert "bay-right" in step.region_ids and "bus" in step.region_ids
    assert "bay-left" not in step.region_ids
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_no_beat_lights_a_bay_that_is_not_supplying():
    trace = simulate()
    for step in TOUR.steps:
        state = trace[step.trace_cursor]
        lit = BAYS & set(step.region_ids)
        assert lit <= {f"bay-{state.supplying_bay}"}, step.id


def test_both_swaps_get_a_beat():
    trace = simulate()
    cursors = [s.trace_cursor for s in TOUR.steps]
    open_steps = [s.step for s in trace if s.batteries_present == 1]
    assert len(open_steps) == 2 and set(open_steps) <= set(cursors)
    assert trace[STEPS["spare-seated"].trace_cursor].swaps_completed == 1


def test_the_longest_stage_gets_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_the_last_beat_states_the_total_the_ledger_computes():
    trace = simulate()
    last = TOUR.steps[-1]
    assert last.trace_cursor == len(trace) - 1
    assert f"{round(trace[-1].delivered_wh_total)} Wh" in last.script
    assert "107 Wh" in last.script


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
    assert base["tour"]["steps"][0]["id"] == "rugged-from-above"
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


def test_the_twins_reading_is_labelled_in_the_narration():
    """The beats that describe how the packs share the load say whose
    account it is, at every level."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        by_id = {s["id"]: s["script"] for s in body["tour"]["steps"]}
        for sid in ("one-bus-two-bays", "load-moves-over"):
            assert "reading" in by_id[sid], (level, sid)


def test_shift_endpoint_serves_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/shift?level=1").json()
    state = body["trace"][5]
    for key in ("powerInterruptions", "batteriesPresent", "swapsCompleted",
                "supplyingBay", "leftBayPack", "rightBayPack", "leftBayWh",
                "rightBayWh", "leftBayDrawnWh", "rightBayDrawnWh",
                "unservedWh", "computeWatts", "displayWatts", "radioWatts",
                "systemWatts", "deliveredWhTotal", "supplyingHours",
                "elapsedSeconds", "durationSeconds", "cycleCost"):
        assert key in state, key
    assert state["leftBayPack"] is None and state["batteriesPresent"] == 1
    assert body["packWhFull"] == 53.5
    assert body["installedWhAtStart"] == 107.0
    assert body["handoverWh"] == 5.35


def test_the_trace_labels_the_twins_reading_at_every_level():
    """The boot and handover steps describe sequential discharge and the
    make-before-break move; every reading level says whose account that is."""
    client = TestClient(api)
    for level in LEVELS:
        trace = client.get(f"/api/shift?level={level}").json()["trace"]
        for state in trace:
            if state["phase"] in ("boot", "handover"):
                assert "reading" in state["description"], (level, state["phase"])


def test_a_step_shows_a_photo_only_of_something_it_lights():
    """A photo appears on a beat that lights the part it shows, never on the
    opening beat, and every photo the tour carries is shown somewhere."""
    from app.tour import PHOTO_REGIONS

    known = set(TOUR_RESPONSE.layers)  # the layer map covers the whole map
    photos = {p.id for p in TOUR_RESPONSE.tour.photos}
    assert photos and set(PHOTO_REGIONS) == photos
    for pid, regions in PHOTO_REGIONS.items():
        assert regions and set(regions) <= known, pid
    steps = TOUR_RESPONSE.tour.steps
    assert steps[0].photo_id is None, "never on the first beat"
    shown = set()
    for step in steps:
        if step.photo_id is None:
            continue
        shown.add(step.photo_id)
        assert set(PHOTO_REGIONS[step.photo_id]) & set(step.region_ids), (
            f"{step.id} shows {step.photo_id!r} but lights none of "
            f"{PHOTO_REGIONS[step.photo_id]}"
        )
    assert shown == photos


#: Step id of each question, in tour order: the hot swap, then the cold spare.
ASKING = ["load-moves-over", "spare-seated"]


def _questions():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert [s.id for s in asking] == ASKING
    return asking


def _asking():
    """The swap question, which sits before the signature step."""
    return _questions()[0]


def test_each_question_sits_on_the_beat_before_what_it_asks_about():
    ids = [s.id for s in TOUR.steps]
    assert ids.index("load-moves-over") == ids.index(SIGNATURE_STEP_ID) - 1
    assert ids.index("spare-seated") == ids.index("spare-in-the-truck") - 1


def test_the_questions_are_authored_at_one_three_and_five():
    reg = registry()
    for step in _questions():
        q = step.question
        for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
            variants = reg.get(text)
            assert variants is not None, f"not wrapped in L(): {text!r}"
            assert {1, 3, 5} <= set(variants), (text, sorted(variants))
            assert len(variants[1]) > len(variants[5]), text


def test_the_endpoint_serves_the_questions_at_every_level():
    client = TestClient(api)
    seen = {}
    for level in LEVELS:
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        asking = [s for s in steps if s["question"] is not None]
        assert [s["id"] for s in asking] == ASKING
        q = asking[0]["question"]
        assert [c["correct"] for c in q["choices"]] == [c.correct for c in _asking().question.choices]
        seen[level] = q
    assert seen[3]["prompt"] == _asking().question.prompt
    assert seen[1] != seen[3] != seen[5]


def test_the_cold_question_agrees_with_the_cold_run():
    """A 90-minute spare cannot boot the machine; a pocket spare can, and the
    numbers in the explanation are the model's."""
    cold_run = run_cold("vehicle90")
    assert cold_run[6].label.endswith("it cannot boot the machine")
    assert run_cold("pocket")[6].label.endswith("the machine boots again")
    text = _questions()[1].question.explanation
    assert f"{cold.threshold_temp(MODEL, 26.0):.1f} °C" in text
    assert f"{spare_temp('vehicle90'):.1f} °C" in text


def test_the_correct_choice_is_the_uninterrupted_swap_the_trace_plays():
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "keeps running" in right.text and "zero" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "No shutdown, no sleep, no charger" in state.description
    assert "power interruptions stays at 0" in state.description
    assert "No shutdown, no sleep, no charger" in q.explanation
