"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the thin client's."""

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
ENDPOINT = {r.id for r in ANATOMY.regions if r.zone == "endpoint"}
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
    assert 6 <= len(steps) <= 10
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0
    assert (steps[-1].camera.w, steps[-1].camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_pins_the_save():
    """Narration and trace agree at the same moment: a file has just been
    saved, the datacentre's count moved, and the device's did not."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].label == "Save — the file lands in the datacentre"
    assert trace[i].files_saved == 1 and trace[i - 1].files_saved == 0
    assert trace[i].session_data_mb > trace[i - 1].session_data_mb
    assert trace[i].user_data_on_device_mb == 0


def test_the_signature_step_shows_both_sides_and_lights_only_the_far_store():
    """The camera holds the device's flash and the datacentre's storage in
    one frame; the storage is lit, the flash is not."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("flash", "profile-store", "link"):
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert "profile-store" in step.region_ids
    assert "flash" not in step.region_ids
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["the-link-drops"]
    assert longest == step.trace_cursor
    assert "link" not in step.region_ids, "a dropped link must not be lit"


def test_beats_light_only_what_the_trace_lights():
    """A beat may light fewer regions than its trace step, never others."""
    trace = simulate()
    for step in TOUR.steps:
        lit = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= lit, (step.id, set(step.region_ids) - lit)


def test_wms_is_lit_on_exactly_one_beat():
    assert [s.id for s in TOUR.steps if "wms" in s.region_ids] == ["check-in-to-wms"]


def test_no_endpoint_region_is_lit_while_the_device_is_dark_except_its_flash():
    trace = simulate()
    for step in TOUR.steps:
        if not trace[step.trace_cursor].device_powered:
            assert ENDPOINT & set(step.region_ids) <= {"flash"}, step.id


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
    assert base["tour"]["steps"][0]["id"] == "desk-and-far-side"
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


def test_the_design_claim_is_always_dells():
    """At the standard level and above, the beat that states the no-local-
    data design claim says whose claim it is."""
    assert "Dell states" in STEPS[SIGNATURE_STEP_ID].script


def test_session_endpoint_serves_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/session?level=1").json()
    save = body["trace"][6]
    for key in ("userDataOnDeviceMb", "sessionDataMb", "filesSaved",
                "unsavedKeystrokesHeld", "deviceConfigKb", "framesInRamMb",
                "pixelsDownMbps", "inputUpKbps", "roundTripMs",
                "workPausedSeconds", "sessionStatus", "linkUp", "devicePowered"):
        assert key in save, key
    assert save["userDataOnDeviceMb"] == 0 and save["filesSaved"] == 1
    assert body["deviceConfigKb"] == 240.0
    assert all(s["userDataOnDeviceMb"] == 0 for s in body["trace"])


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
    """The correct choice is the pinned trace step's ledger: the file is written to the storage beside the desktop and user data on device reads 0."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    state = simulate()[signature.trace_cursor]
    pinned = f"{state.label} {state.description}".lower()
    for phrase in ['storage beside the desktop', 'user data on device reads 0']:
        assert phrase in right.text.lower(), phrase
        assert phrase in pinned, phrase
    for phrase in ['runs in the datacentre']:
        assert phrase in q.explanation.lower(), phrase
        assert phrase in pinned, phrase
    for wrong in (c for c in q.choices if not c.correct):
        assert wrong.text != right.text


def test_the_heat_beat_says_what_the_thermal_model_computes():
    """The one beat whose claim is not the trace's: it must be the model's."""
    from app.thermal import build

    step = STEPS["touch-limit-sets-the-watts"]
    flat, behind = build(25.0, "flat"), build(25.0, "behind-monitor")
    al = {p.id: p for p in flat.profiles}["aluminium"]
    hidden = {p.id: p for p in behind.profiles}["aluminium"]
    for text in (step.script, registry()[step.script][5]):
        assert f"{al.max_power_touch_w:.1f} W" in text
        assert f"{hidden.max_power_touch_w:.1f} W" in text
    assert all(p.binding == "touch" for p in flat.profiles + behind.profiles)
