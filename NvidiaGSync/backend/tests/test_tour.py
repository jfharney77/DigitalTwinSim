"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is G-SYNC's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY, SOURCE_SIDE
from app.engine import TRIGGER, fixed_refresh_table, simulate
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
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_id_is_the_assigned_one():
    assert SIGNATURE_STEP_ID == "display-waits-for-the-gpu"


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_trace_step_that_makes_the_same_claim():
    """Narration and trace agree at the same moment: uneven frames inside the
    range, where the fixed refresh tears or waits and variable refresh does
    neither."""
    trace = simulate()
    s = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert s.phase == "uneven"
    assert s.label == "Uneven frames — the display waits for the GPU"
    assert s.torn_frames == 0 and s.ms_waited_for_refresh == 0
    assert s.variable.step_torn_frames == 0 and s.variable.step_wait_ticks == 0
    assert s.fixed_tearing.step_torn_frames == 16
    assert s.fixed_vsync.step_ms_waited == 21.528
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "The display waits for the GPU" in script
    assert "16 tears and 21.5 ms" in script


def test_the_signature_step_lights_the_trigger_and_the_path_to_the_panel():
    """The lit path starts at the one region that starts a scan, on the GPU's
    side, and runs to the panel; every lit region is lit in the trace too."""
    step = STEPS[SIGNATURE_STEP_ID]
    s = simulate()[step.trace_cursor]
    assert step.region_ids[0] == TRIGGER
    assert step.region_ids[-1] == "panel"
    assert set(step.region_ids) <= set(s.active_regions)
    assert [r for r in step.region_ids if r in SOURCE_SIDE] == [TRIGGER]
    cam = step.camera
    for rid in step.region_ids:
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_fixed_refresh_beat_comes_first_and_pins_the_same_frames():
    ids = list(STEPS)
    assert ids.index("tear-or-wait") < ids.index(SIGNATURE_STEP_ID)
    assert STEPS["tear-or-wait"].trace_cursor == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert "16 torn frames" in STEPS["tear-or-wait"].script


def test_the_history_beat_is_the_only_one_that_lights_the_module():
    lit = [s.id for s in TOUR.steps if "module-2013" in s.region_ids]
    assert lit == ["module-became-a-scaler"]
    assert "7 January 2026" in STEPS["module-became-a-scaler"].script


def test_the_edge_beats_pin_the_edge_steps_and_quote_their_numbers():
    trace = simulate()
    low = trace[STEPS["below-the-floor"].trace_cursor]
    assert low.phase == "low" and low.repeated_scans == 13
    assert low.variable.step_ms_waited == 1.389
    assert "13 repeat scans" in STEPS["below-the-floor"].script
    assert "1.39 ms" in STEPS["below-the-floor"].script
    assert "illustrative" in STEPS["below-the-floor"].script
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["below-the-floor"].trace_cursor

    top = trace[STEPS["above-the-ceiling"].trace_cursor]
    assert top.phase == "ceiling" and round(top.variable.step_ms_waited, 1) == 10.4
    assert "10.4 ms" in STEPS["above-the-ceiling"].script
    assert "policy" in STEPS["above-the-ceiling"].region_ids


def test_the_pulsar_beat_pins_the_strobed_step_and_labels_the_claim():
    trace = simulate()
    step = STEPS["pulsar-follows-the-frame"]
    s = trace[step.trace_cursor]
    assert s.pulsar_enabled and s.strobed_scans == 16
    assert step.region_ids == ["panel", "backlight"]
    assert "NVIDIA's claim" in step.script


def test_the_ledger_beat_quotes_the_final_totals():
    last = simulate()[-1]
    script = STEPS["the-time-ledger"].script
    assert STEPS["the-time-ledger"].trace_cursor == last.step
    assert last.fixed_tearing.torn_frames == 53 and "53 torn frames" in script
    assert round(last.fixed_vsync.ms_waited, 1) == 61.2 and "61.2 ms" in script
    assert last.frames_in_range == 44 and "44 frames" in script
    assert round(last.ms_waited_outside_range, 1) == 11.8 and "11.8 ms" in script
    sixty = next(r for r in fixed_refresh_table() if r["refresh_hz"] == 60)
    assert round(sixty["ms_waited"]) == 753 and "753 ms" in script


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), f"{step.id}: levels {sorted(variants)}"
        assert len(variants[1]) > len(variants[5]), step.id
    intro = reg.get(TOUR.intro)
    assert intro is not None and {1, 3, 5} <= set(intro)


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "two-clocks"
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


def test_frames_endpoint_serves_the_hero_counters_and_the_three_paths():
    client = TestClient(api)
    body = client.get("/api/frames?level=1").json()
    step = body["trace"][2]
    for key in ("tornFrames", "msWaitedForRefresh", "fixedTearing", "fixedVsync",
                "variable", "framesInRange", "framesBelowRange", "framesAboveRange",
                "repeatedScans", "repeatCollisions", "msWaitedOutsideRange",
                "tornFramesIfCeilingTears", "pulsarEnabled", "strobedScans",
                "backlightOnTicks", "frames", "elapsedMs", "cycleCost"):
        assert key in step, key
    assert step["tornFrames"] == 0 and step["msWaitedForRefresh"] == 0
    assert step["fixedTearing"]["stepTornFrames"] == 16
    assert step["fixedVsync"]["stepMsWaited"] == 21.528
    assert step["frames"][0]["vsyncWaitTicks"] >= 0
    assert "tearFraction" in step["frames"][0]
    assert body["maxRefreshHz"] == 360 and body["minRefreshHz"] == 48
    assert body["ticksPerSecond"] == 72000
    assert [r["refreshHz"] for r in body["fixedRefreshTable"]] == [60, 144, 360]
    assert client.get("/api/health").status_code == 200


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
    """Inside the range variable refresh gives neither tears nor waiting, as the pinned trace step counts."""
    phrase = "0 torn frames and 0 ms waited"
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    state = simulate()[signature.trace_cursor]
    assert phrase in f"{state.label} {state.description}"
    assert phrase in right.text
    assert phrase in q.explanation
    for wrong in (c for c in q.choices if not c.correct):
        assert phrase not in wrong.text
