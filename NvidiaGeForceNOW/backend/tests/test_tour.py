"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the stream's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import LOOP, SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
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


def test_the_signature_step_id_is_the_one_the_course_links():
    assert SIGNATURE_STEP_ID == "round-trip-is-the-budget"


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 10  # ten since DCI-140 added the jitter beat
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0
    assert (steps[-1].camera.w, steps[-1].camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_pins_the_closed_round_trip():
    """Narration and trace agree at the same moment: the loop is closed and
    the ledger sums to the round trip."""
    trace = simulate()
    s = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert s.label == "Photon — the round trip closes at 42.5 ms"
    assert s.phase == "photon" and s.round_trip_us == 42_500
    assert s.round_trip_us == (
        s.input_us + s.uplink_us + s.render_us + s.encode_us
        + s.downlink_us + s.decode_us + s.display_us
    )
    assert 2 * s.network_us > s.round_trip_us
    assert s.game_data_on_device_gb == 0 and s.render_watts_at_device == 0


def test_the_signature_step_lights_the_whole_loop_and_frames_the_empty_space():
    step = STEPS[SIGNATURE_STEP_ID]
    assert step.region_ids == LOOP
    assert set(step.region_ids) == set(simulate()[step.trace_cursor].active_regions)
    cam = step.camera
    for rid in LOOP + ["gpu-space"]:
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_longest_stage_gets_its_own_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["the-crossing-back"]
    assert step.trace_cursor == longest and trace[longest].phase == "downlink"
    assert "downlink" in step.region_ids


def test_the_degradation_and_the_adaptation_each_get_a_beat():
    trace = simulate()
    assert trace[STEPS["the-path-narrows"].trace_cursor].phase == "degrade"
    assert trace[STEPS["smaller-picture-on-time"].trace_cursor].phase == "adapt"
    for sid in ("the-path-narrows", "smaller-picture-on-time"):
        assert "downlink" in STEPS[sid].region_ids


def test_beats_light_only_what_the_trace_lights():
    """A beat may light fewer regions than its trace step, never others."""
    trace = simulate()
    for step in TOUR.steps:
        lit = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= lit, (step.id, set(step.region_ids) - lit)


def test_the_empty_gpu_space_is_never_lit():
    for step in TOUR.steps:
        assert "gpu-space" not in step.region_ids, step.id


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
    assert base["tour"]["steps"][0]["id"] == "device-network-rig"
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


def test_the_gaps_are_stated_where_the_claim_is_made():
    """At the standard level the signature beat says the split is
    illustrative and attributes the 80 ms limit to NVIDIA; the adaptation
    beat says NVIDIA publishes no rules."""
    sig = STEPS[SIGNATURE_STEP_ID].script
    assert "illustrative" in sig and "NVIDIA's" in sig and "no tolerance" in sig
    assert "NVIDIA does not publish" in STEPS["smaller-picture-on-time"].script
    assert "NVIDIA requires" in STEPS["the-click-leaves"].script
    assert "NVIDIA describes" in STEPS["game-starts-in-the-cloud"].script


def test_related_twins_are_named():
    text = " ".join(s.script for s in TOUR.steps)
    for twin in ("DellProPrecision7R1", "DellThinClient", "NvidiaGeForceRTX5090"):
        assert twin in text, twin


def test_stream_endpoint_serves_the_ledger_and_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/stream?level=1").json()
    photon = body["trace"][8]
    for key in ("inputUs", "uplinkUs", "renderUs", "encodeUs", "downlinkUs",
                "decodeUs", "displayUs", "roundTripUs", "networkUs",
                "queueDelayUs", "rawMbps", "bitrateMbps", "compressionRatio",
                "linkCapacityMbps", "inputUpKbps", "framesSent",
                "framesPastDeadline", "gameDataOnDeviceGb",
                "gameDataInCloudGb", "renderWattsAtDevice", "cloudWatts",
                "deviceFrameMb", "streamWidth", "streamHeight", "streamFps",
                "sessionStatus", "cycleCost"):
        assert key in photon, key
    assert photon["roundTripUs"] == 42500 and photon["networkUs"] == 23500
    arith = body["arithmetic"]
    assert arith["localRoundTripUs"] == 13000
    assert arith["roundTripAtLimitUs"] == 102500
    assert arith["lateFramesWithoutAdapting"] == 117
    assert all(s["gameDataOnDeviceGb"] == 0 for s in body["trace"])
    assert all(s["renderWattsAtDevice"] == 0 for s in body["trace"])
    assert body["trace"][-1]["framesPastDeadline"] == 38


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
    """The correct choice is the share the pinned trace step computes: the network's two crossings are 55 percent of the budget."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    state = simulate()[signature.trace_cursor]
    pinned = f"{state.label} {state.description}".lower()
    for phrase in ['55 percent']:
        assert phrase in right.text.lower(), phrase
        assert phrase in pinned, phrase
    for phrase in ['23.5 ms', '42.5 ms']:
        assert phrase in q.explanation.lower(), phrase
        assert phrase in pinned, phrase
    for wrong in (c for c in q.choices if not c.correct):
        assert wrong.text != right.text


def test_the_jitter_beat_quotes_the_path_trace():
    """DCI-140: the beat's 68.2 ms is the busy Wi-Fi path's closed round trip."""
    from app.jitter import path_trace

    step = STEPS["ping-is-the-mean"]
    assert simulate()[step.trace_cursor].phase == "steady"
    photon = next(s for s in path_trace("wifi-busy") if s.phase == "photon")
    assert f"{photon.round_trip_us / 1000:.1f} ms" in step.script
    assert "estimates" in step.script
