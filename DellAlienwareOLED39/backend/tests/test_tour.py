"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the AW3926QW's."""

from __future__ import annotations

import pathlib
import re

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import HUD_ZONE, TOP_ROW, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
PIXELS = {r.id for r in ANATOMY.regions if r.kind == "pixels"}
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


def test_the_signature_id_is_the_assigned_one():
    assert SIGNATURE_STEP_ID == "every-pixel-its-own-light"


def test_whole_monitor_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_trace_step_that_makes_the_same_claim():
    """Narration and trace agree at the same moment: the dark scene, where
    black zones are off, backlight watts is zero and emission is small."""
    trace = simulate()
    s = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert s.phase == "dark"
    assert s.label == "A dark scene — black costs nothing"
    assert s.backlight_watts == 0
    assert all(s.zone_nits[z] == 0 for z in TOP_ROW)
    assert 0 < s.emission_watts < s.electronics_watts


def test_the_signature_step_lights_exactly_the_emitting_zones():
    """The camera holds the whole panel, and the tour lights the zones the
    trace says are emitting: the black zones stay unlit in both."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    s = trace[step.trace_cursor]
    assert set(step.region_ids) == PIXELS & set(s.active_regions)
    assert not set(TOP_ROW) & set(step.region_ids)
    cam = step.camera
    for rid in PIXELS:
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_limiter_beat_pins_the_white_scene():
    trace = simulate()
    step = STEPS["the-limiter-dims-white"]
    assert trace[step.trace_cursor].phase == "bright"
    assert trace[step.trace_cursor].limiter_active
    assert PIXELS <= set(step.region_ids) and "tcon" in step.region_ids


def test_the_fast_mode_beat_pins_the_fast_step():
    trace = simulate()
    step = STEPS["a-quarter-of-the-pixels-twice-as-often"]
    assert trace[step.trace_cursor].mode == "fhd-330"
    assert "scaler" in step.region_ids


def test_the_hud_beat_lights_the_zone_that_leads():
    trace = simulate()
    step = STEPS["a-static-hud-wears-one-corner"]
    s = trace[step.trace_cursor]
    assert s.phase == "hud" and s.lead_zone == HUD_ZONE
    assert step.region_ids == [HUD_ZONE]


def test_the_longest_stage_gets_a_beat_that_lights_no_pixel():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["compensation-in-the-dark"]
    assert longest == step.trace_cursor
    assert trace[longest].compensation_running
    assert not PIXELS & set(step.region_ids)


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
    assert base["tour"]["steps"][0]["id"] == "monitor-from-the-front"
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


def test_illustrative_watts_are_labelled_wherever_they_are_quoted():
    """Any beat that quotes a wattage says it is illustrative."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if re.search(r"\d W\b|\b(\d+|twelve|nine) watts\b", s["script"]):
                if s["id"] == "the-ledger-closes":
                    continue  # recaps figures already labelled in earlier beats
                assert "illustr" in s["script"], (level, s["id"])


def test_session_endpoint_serves_the_hero_counter_and_the_ledgers():
    client = TestClient(api)
    body = client.get("/api/session?level=1").json()
    step = body["trace"][1]
    for key in ("backlightWatts", "emissionWatts", "electronicsWatts", "panelWatts",
                "zoneNits", "zoneWear", "leadZone", "limiterCeilingNits",
                "addressedPixels", "emittersPerAddressedPixel", "pixelRateMpps",
                "uncompensatedSpread", "compensationRunning", "emissionWh", "wallWh"):
        assert key in step, key
    assert step["backlightWatts"] == 0
    assert "px-r1c1" in step["zoneNits"]
    assert body["physicalPixels"] == 5120 * 2160
    assert body["limiter"][0]["windowPercent"] == 1.5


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


# --- The question (spec 29) -------------------------------------------------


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


def test_the_correct_choice_is_what_the_dark_scene_step_computes():
    """Black costs nothing: the correct choice says so, and the pinned trace
    step has the top row at zero nits with no backlight."""
    q = _asking().question
    correct = next(c for c in q.choices if c.correct)
    assert "nothing" in correct.text
    step = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "nothing" in step.label
    assert step.backlight_watts == 0
    assert all(step.zone_nits[z] == 0 for z in TOP_ROW)
    assert "exactly nothing" in q.explanation and "exactly nothing" in step.description
