"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the monitor's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.room import room_response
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


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 10
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_the_switch():
    """Narration and trace agree at the same moment: every device moves to
    the desktop in one step and the laptop's call is left with none."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "kvm"
    assert trace[i].label == "Switch to the desktop: every device moves at once"
    assert set(trace[i].devices_on.values()) == {"desktop"}
    assert set(trace[i - 1].devices_on.values()) == {"laptop"}
    assert trace[i].call_active and trace[i].call_devices == 0
    assert trace[i - 1].call_devices == 3
    assert trace[i].devices_split == 0
    assert "0 of 3" in STEPS[SIGNATURE_STEP_ID].script


def test_the_signature_step_shows_the_whole_desk_with_nothing_peeled():
    step = STEPS[SIGNATURE_STEP_ID]
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert step.layer_reveal == 0
    kinds = {BOXES[r].kind for r in step.region_ids}
    assert {"host", "kvm", "hub", "camera", "capture", "driver"} <= kinds
    assert sum(BOXES[r].kind == "host" for r in step.region_ids) == 2


def test_the_signature_step_is_the_longest_stage():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_the_shutter_comes_before_the_switch_and_the_return_after():
    """The tour tells it in the order the twin argues it: a loss that costs
    nothing to undo, then one that does."""
    ids = list(STEPS)
    assert ids.index("shutter-blanks-the-camera-stays") < ids.index(SIGNATURE_STEP_ID)
    assert ids.index(SIGNATURE_STEP_ID) < ids.index("back-but-not-in-the-call")
    trace = simulate()
    shut = trace[STEPS["shutter-blanks-the-camera-stays"].trace_cursor]
    back = trace[STEPS["back-but-not-in-the-call"].trace_cursor]
    assert shut.shutter_closed and not shut.camera_image and shut.call_devices == 3
    assert back.usb_host == "laptop" and back.call_devices == 0 and back.reselect_pending == 3


def test_the_room_beat_is_pinned_to_the_join_and_quotes_the_room_model():
    step = STEPS["the-room-is-part-of-the-call"]
    assert simulate()[step.trace_cursor].phase == "join"
    for r in room_response().rooms[:2]:
        assert f"{r.sabine_seconds:.2f}" in step.script


def test_the_power_beat_is_pinned_to_the_step_whose_ledger_it_reads():
    s = simulate()[STEPS["where-the-watts-go"].trace_cursor]
    script = STEPS["where-the-watts-go"].script
    assert f"{s.wall_watts} W" in script
    assert f"{s.monitor_watts} W" in script and "124 W" in script
    assert s.wall_watts == s.monitor_watts + s.pd_watts_to_laptop + s.downstream_watts


def test_lit_regions_are_lit_in_the_trace_at_that_moment():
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
    assert base["tour"]["steps"][0]["id"] == "a-call-room-in-a-monitor"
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


def test_vendor_figures_are_always_attributed():
    """Any beat, at any level, that quotes 90 W, 205 W or 20.9 W says whose
    figure it is."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            for needle in ("90 W", "90 watts", "205 W", "205 watts", "20.9 W", "20.9 watts"):
                if needle in text:
                    assert "Dell" in text, (level, s["id"], needle)


def test_desk_endpoint_serves_the_hero_counter_and_the_ledgers():
    client = TestClient(api)
    body = client.get("/api/desk?level=1").json()
    state = body["trace"][6]
    for key in ("laptopPlugged", "videoHost", "usbHost", "devicesOn", "devicesSplit",
                "cameraInUse", "shutterClosed", "cameraImage", "callActive",
                "callCamera", "callMicrophones", "callSpeakers", "callDevices",
                "cfCallDevices", "reselectPending", "callDevicesLost",
                "pdContractWatts", "pdWattsToLaptop", "downstreamWatts",
                "monitorWatts", "wallWatts", "regionOwners", "hosts",
                "elapsedMs", "cycleCost", "activeRegions"):
        assert key in state, key
    for key in ("link", "connected", "cables", "hasVideo", "hasUsb", "devices",
                "inCall", "chargeWatts"):
        assert key in state["hosts"][0], key
    assert state["usbHost"] == "desktop" and state["devicesSplit"] == 0
    assert state["callDevices"] == 0 and state["cfCallDevices"] == 3
    assert body["pdWatts"] == 90.0 and body["maxWallWatts"] == 205.0
    assert body["operatingWatts"] == 20.9 and body["standbyWatts"] == 0.5
    assert body["devices"] == ["hub", "camera", "microphones", "speakers", "ethernet"]
    assert body["viz"]["heroCounters"][0]["field"] == "devicesSplit"
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/desk?level=9").status_code == 422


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
    """The correct choice, the explanation and the trace step the signature
    beat pins all carry the same claim, in the same words."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert right.text.startswith("None")
    assert "0 of 3" in q.explanation
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "0 of 3" in state.description
    assert state.call_devices == 0 and state.cf_call_devices == 3
    for wrong in (c for c in q.choices if not c.correct):
        assert not wrong.text.startswith("None")
