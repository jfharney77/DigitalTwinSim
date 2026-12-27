"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the controller's."""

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
    assert 6 <= len(steps) <= 9
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_is_the_step_where_the_save_completes():
    """Narration and trace agree at the same moment: the server is dark, the
    controller is on its pack, the image has just become whole, and every
    acknowledged write is on the drives or in flash."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    s, prev = trace[i], trace[i - 1]
    assert s.phase == "save"
    assert s.label == "The save completes — every acknowledged write is in flash"
    assert not s.server_power and s.controller_source == "pack"
    assert s.save_percent == 100 and prev.save_percent < 100
    assert s.writes_in_flash == prev.writes_in_cache > 0 and s.writes_in_cache == 0
    assert s.writes_acknowledged == s.writes_on_drives + s.writes_in_flash
    assert s.acknowledged_writes_lost == 0


def test_the_signature_step_frames_and_lights_only_the_controller():
    """Cache, flash, chip and pack are in frame and lit, they are exactly
    what the trace lights at that step, and the peel is at its deepest."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    inside = {r.id for r in ANATOMY.regions if r.zone == "controller"}
    for rid in inside:
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(step.region_ids) == inside
    assert set(step.region_ids) == set(simulate()[step.trace_cursor].active_regions)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_early_acknowledgement_beat_comes_before_the_signature():
    ids = list(STEPS)
    assert ids.index("done-before-the-drives") < ids.index(SIGNATURE_STEP_ID)
    s = simulate()[STEPS["done-before-the-drives"].trace_cursor]
    assert s.phase == "ack" and s.writes_in_cache > 0 and s.cache_policy == "write-back"


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["no-promise-without-the-energy"].trace_cursor


def test_the_outside_is_peeled_from_the_cut_until_power_returns():
    """From the cut beat to the dark beat the tour has peeled the server away,
    and those are the beats pinned to steps with no server power."""
    trace = simulate()
    for step in TOUR.steps:
        dark = not trace[step.trace_cursor].server_power
        if dark:
            assert step.layer_reveal >= 1, step.id
            assert all(BOXES[r].zone == "controller" for r in step.region_ids), step.id
    assert sum(not trace[s.trace_cursor].server_power for s in TOUR.steps) == 3


def test_the_dark_beat_points_at_the_flash_and_the_replay_beat_at_the_drives():
    trace = simulate()
    dark = STEPS["three-days-of-nothing"]
    assert trace[dark.trace_cursor].phase == "dark" and dark.region_ids == ["flash"]
    replay = STEPS["the-interrupted-job-is-finished"]
    s = trace[replay.trace_cursor]
    assert s.phase == "flush" and s.writes_on_drives == s.writes_acknowledged
    assert {"drive-1", "drive-2", "drive-3", "drive-4", "flash"} <= set(replay.region_ids)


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
    assert base["tour"]["steps"][0]["id"] == "between-the-host-and-the-drives"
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


def test_illustrative_joules_are_never_passed_off_as_dells():
    """Any beat, at any level, that quotes the pack's joules says they are
    illustrative or made up, except the terse expert register."""
    client = TestClient(api)
    for level in (1, 2, 3):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if " J" in text or "joules" in text:
                assert (
                    "illustrative" in text or "made-up" in text
                ), (level, s["id"])


def test_write_endpoint_serves_the_hero_counter_the_ledger_and_the_contrast():
    client = TestClient(api)
    body = client.get("/api/write?level=1").json()
    state = body["trace"][9]
    for key in ("acknowledgedWritesLost", "writesAcknowledged", "writesOnDrives",
                "writesInCache", "writesInFlash", "writesPending",
                "unackedWritesDropped", "serverPower", "controllerSource",
                "cachePolicy", "packJoules", "packPercent", "packArmed",
                "exposedMb", "savePercent", "ackLatencyUs", "elapsedMs",
                "cycleCost", "activeRegions"):
        assert key in state, key
    assert state["acknowledgedWritesLost"] == 0 and state["writesInFlash"] == 20480
    assert body["writeKib"] == 64
    for key in ("cacheGb", "flashWriteMbPerS", "saveSeconds", "saveWatts",
                "saveJoules", "packNewJoules", "packAgedJoules",
                "armThresholdJoules", "marginNew", "marginAged", "basis"):
        assert key in body["energy"], key
    assert [p["case"] for p in body["policies"]] == [
        "write-back-protected", "write-through", "write-back-unprotected",
    ]
    for key in ("packJoulesAtCut", "ackLatencyUs", "exposedAtCut",
                "acknowledgedWritesLost", "writesAcknowledged"):
        assert key in body["policies"][0], key
    assert body["policies"][2]["acknowledgedWritesLost"] == 20480
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/write?level=9").status_code == 422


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
    """The correct choice sends the acknowledged writes to flash, which is
    where the trace step the signature beat pins has put every one of them."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "flash" in right.text
    trace = simulate()
    s = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    asked = trace[_asking().trace_cursor]
    assert asked.writes_in_cache == s.writes_in_flash == 20_480
    assert s.writes_in_cache == 0 and s.acknowledged_writes_lost == 0
    assert not s.server_power and s.controller_source == "pack"
    assert "20,480" in q.prompt and "20,480 in flash" in q.explanation
