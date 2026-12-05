"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is DRIVE Hyperion's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.models import SENSOR_KINDS
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
SENSORS = {r.id for r in ANATOMY.regions if r.kind in SENSOR_KINDS}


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


def test_the_signature_id_is_the_one_deep_links_use():
    assert SIGNATURE_STEP_ID == "fault-without-a-gap"


def test_six_to_nine_beats_exterior_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_fault():
    """The narration and the trace say the same thing at the same moment:
    channel A is down at speed, channel B is hot, and the vehicle has not
    been a second without a safe controller."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "fault"
    assert state.label == "Channel A faults at speed; the actuators hold"
    assert state.channel_states == ["faulted", "standby"]
    assert trace[i - 1].channel_states == ["driving", "standby"]
    assert state.failed_regions == ["thor-a"]
    assert state.automated and state.speed_kph > 0
    assert state.safe_controllers == 1
    assert state.seconds_without_a_safe_controller == 0
    assert state.handover_gap_ms == 120 and state.handover_gap_metres == 3.0


def test_the_signature_step_lights_the_channel_that_was_ready():
    """The beat lights the hot channel, the cross-check that told it, and
    the actuators holding: the eye goes to what closed the gap. Nothing of
    the failed channel is lit, and the camera frames the whole map."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert set(step.region_ids) == set(state.active_regions) - SENSORS - {"feed-a"}
    assert not any(r.endswith("-a") for r in step.region_ids)
    assert {"thor-b", "os-b", "crosscheck", "actuation"} <= set(step.region_ids)
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_sensor_beat_lights_all_four_groups_and_only_them():
    trace = simulate()
    step = STEPS["thirty-six-sensors"]
    assert set(step.region_ids) == SENSORS
    assert trace[step.trace_cursor].phase == "selftest"


def test_the_verified_beat_pins_two_safe_controllers_before_departure():
    trace = simulate()
    step = STEPS["two-verified-channels"]
    state = trace[step.trace_cursor]
    assert state.phase == "ready" and state.safe_controllers == 2
    assert not state.automated
    assert {"thor-a", "thor-b", "crosscheck"} <= set(step.region_ids)


def test_the_shadow_beat_pins_the_cruise_and_no_second_command_path():
    trace = simulate()
    step = STEPS["one-drives-one-shadows"]
    state = trace[step.trace_cursor]
    assert state.phase == "cruise" and state.authority == "a"
    assert state.shadow_ms == 660_000
    assert "link-a" in step.region_ids and "link-b" not in step.region_ids


def test_the_no_arbiter_beat_frames_both_paths_and_the_vehicle():
    step = STEPS["no-arbiter"]
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in ("link-a", "link-b", "actuation"):
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert simulate()[step.trace_cursor].single_points_of_failure == 0


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["a-stop-not-the-trip"]
    assert longest == step.trace_cursor
    assert trace[longest].phase == "mrm"
    assert "link-b" in step.region_ids
    assert step.trace_cursor > STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_no_beat_lights_a_region_the_trace_has_dark():
    """The tour never shows something on that the engine says is off."""
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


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
    assert base["tour"]["steps"][0]["id"] == "two-computers-one-vehicle"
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


def test_the_drive_endpoint_serves_the_trace_and_the_counterfactuals():
    client = TestClient(api)
    body = client.get("/api/drive").json()
    assert len(body["trace"]) == len(simulate())
    last = body["trace"][-1]
    assert last["secondsWithoutASafeController"] == 0
    assert last["singlePointsOfFailure"] == 0
    assert last["authorityMsA"] == 660_000 and last["handoverGapMs"] == 120
    assert last["channelStates"] == ["faulted", "driving"]
    assert len(body["counterfactuals"]) == 3
    assert client.get("/api/health").status_code == 200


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


def test_a_step_shows_a_photo_only_of_a_region_it_lights():
    """future_enhancements/03: a photo appears only on a beat that lights a
    region it illustrates, never on the first beat, and every photo the tour
    carries is local, used and mapped to real regions."""
    import pathlib

    from app.anatomy import ANATOMY
    from app.tour import PHOTO_REGIONS, TOUR_RESPONSE

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    tour = TOUR_RESPONSE.tour
    photos = {p.id: p for p in tour.photos}
    assert photos and set(photos) == set(PHOTO_REGIONS)
    region_ids = {r.id for r in ANATOMY.regions}
    for pid, regions in PHOTO_REGIONS.items():
        assert regions and set(regions) <= region_ids, pid
        assert photos[pid].url.startswith("/photos/"), pid
        assert (public / photos[pid].url.lstrip("/")).is_file(), pid
        assert photos[pid].caption.strip() and photos[pid].credit.strip(), pid
    assert tour.steps[0].photo_id is None, "never on the first beat"
    shown = set()
    for step in tour.steps:
        if step.photo_id is None:
            continue
        shown.add(step.photo_id)
        lit = set(PHOTO_REGIONS[step.photo_id]) & set(step.region_ids)
        assert lit, f"{step.id} shows {step.photo_id} and lights none of its regions"
    assert shown == set(photos), "a photo no step shows"


def test_region_photos_are_the_tours_photos():
    """The anatomy page and the tour show the same file, caption and credit,
    and a region carries a photograph only if the photograph illustrates it."""
    from app.anatomy import ANATOMY
    from app.tour import PHOTO_REGIONS, TOUR_RESPONSE

    by_url = {p.url: p for p in TOUR_RESPONSE.tour.photos}
    attached = [r for r in ANATOMY.regions if r.photo is not None]
    assert attached
    for r in attached:
        photo = by_url[r.photo.url]
        assert (r.photo.caption, r.photo.credit) == (photo.caption, photo.credit), r.id
        assert r.id in PHOTO_REGIONS[photo.id], r.id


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
    keywords = ['no time at all', 'zero']
    right = next(c for c in q.choices if c.correct)
    for text in reg[right.text].values():
        assert any(k in text.lower() for k in keywords), text
    for wrong in (c for c in q.choices if not c.correct):
        for text in reg[wrong.text].values():
            assert not any(k in text.lower() for k in keywords), text
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    pinned = _simulate()[signature.trace_cursor]
    assert "Seconds without a safe controller still reads zero" in pinned.description
