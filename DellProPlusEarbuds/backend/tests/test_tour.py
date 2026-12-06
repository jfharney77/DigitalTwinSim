"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the earbuds'."""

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


def test_the_signature_step_pins_the_switch():
    """Narration and trace agree at the same moment: a call on the laptop has
    just taken the audio from the phone's media, and one host is heard."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "switch"
    assert trace[i].label == "A Teams call rings on the laptop: the call takes the audio"
    assert trace[i].hosts_heard == trace[i - 1].hosts_heard == 1
    assert (trace[i - 1].active_host, trace[i].active_host) == ("phone", "laptop")
    assert trace[i].paused_host == "phone" and trace[i].hosts_wanting == 2


def test_the_signature_step_frames_both_paths_and_the_speakers():
    """Both hosts, both radio paths, the controller and the speakers are in
    frame and lit: the whole choice is visible at once."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    path = ["laptop", "receiver", "receiver-link", "phone", "bluetooth-link",
            "multipoint", "speakers"]
    for rid in path:
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(path) == set(step.region_ids)
    assert set(simulate()[step.trace_cursor].heard_regions) <= set(step.region_ids)


def test_the_media_beat_comes_just_before_the_signature():
    ids = list(STEPS)
    assert ids.index("music-from-the-phone") == ids.index(SIGNATURE_STEP_ID) - 1
    before = simulate()[STEPS["music-from-the-phone"].trace_cursor]
    assert (before.active_host, before.stream) == ("phone", "media")


def test_nothing_is_heard_on_any_beat_before_the_media_beat():
    trace = simulate()
    media = list(STEPS).index("music-from-the-phone")
    for step in TOUR.steps[:media]:
        assert trace[step.trace_cursor].hosts_heard == 0, step.id


def test_the_longest_stage_gets_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_the_unlinked_hosts_are_lit_only_on_the_beat_about_them():
    """The desk PC and the hosts at home are never lit in the trace; the one
    beat that points at them is pinned to a step where both links are taken."""
    trace = simulate()
    lit_on = [s.id for s in TOUR.steps if {"desk-pc", "elsewhere"} & set(s.region_ids)]
    assert lit_on == ["paired-is-not-connected"]
    s = trace[STEPS["paired-is-not-connected"].trace_cursor]
    assert (s.hosts_paired, s.hosts_connected) == (5, 2)


def test_other_lit_regions_are_lit_in_the_trace_at_that_step():
    trace = simulate()
    for step in TOUR.steps:
        if step.id == "paired-is-not-connected":
            continue
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_the_uplink_beat_is_pinned_to_an_open_microphone_in_transparency():
    s = simulate()[STEPS["the-way-out-and-the-mode"].trace_cursor]
    assert s.mic_open and s.listening_mode == "transparency"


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
    assert base["tour"]["steps"][0]["id"] == "five-remembered-none-connected"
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


def test_any_beat_that_states_who_wins_says_it_is_the_twins_rule():
    """At every level, a beat that says a call beats or outranks media says
    whose rule that is."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if "outranks" in text or "beats" in text or "preempts" in text:
                assert "twin" in text, (level, s["id"])


def test_day_endpoint_serves_the_counts_and_the_arbitration_table():
    client = TestClient(api)
    body = client.get("/api/day?level=1").json()
    state = body["trace"][6]
    for key in ("hostsPaired", "hostsConnected", "hostsHeard", "hostsWaiting",
                "hostsNotLinked", "hostsWanting", "hostsHeardBeyondOne",
                "activeHost", "activePath", "stream", "pausedHost",
                "listeningMode", "micOpen", "caseOpen", "earbudsInCase",
                "receiverInCase", "heardRegions", "hosts", "elapsedMs",
                "cycleCost", "activeRegions"):
        assert key in state, key
    assert (state["hostsPaired"], state["hostsConnected"], state["hostsHeard"]) == (5, 2, 1)
    assert state["hosts"][0] == {
        "id": "laptop", "label": "Laptop", "path": "receiver", "status": "ringing",
        "paired": True, "connected": True, "heard": True,
    }
    assert body["pairingLimit"] == 8
    assert [r["id"] for r in body["arbitration"]][0] == "call-over-media"
    assert "twin's own rule" in body["arbitrationNote"]
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/day?level=9").status_code == 422


def test_the_tour_carries_no_photographs():
    """None are licensed. (The template's test that a step shows a photo only
    of something it lights was deleted with the template's photographs.)"""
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
    """The correct choice is the call alone with the phone paused; the trace
    does exactly that at the step the signature beat pins, and the
    explanation says the order is the twin's."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "call only" in right.text and "paused" in right.text and "one host" in right.text
    trace = simulate()
    at = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert at.active_host == "laptop" and at.stream == "call" and at.paused_host == "phone"
    assert at.hosts_heard == 1
    asked = trace[_asking().trace_cursor]
    assert asked.active_host == "phone" and asked.stream == "media"
    assert "the order is the twin's" in q.explanation
    assert "publishes no arbitration" in q.explanation
