"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Pro 14 Premium's."""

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
HOST = {r.id for r in ANATOMY.regions if r.zone == "host"}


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
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_repair_below_the_os():
    """Narration and trace agree at the same moment: the KVM session is
    open, Windows is not running, and the path has no OS hop."""
    trace = simulate()
    s = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert s.phase == "repair"
    assert s.label == "The screen below the operating system — the repair"
    assert s.kvm_session_open and not s.os_running
    assert s.channel == "out-of-band" and s.os_hops_on_path == 0
    assert not s.in_band_reachable
    assert s.devices_shipped == 0


def test_the_signature_step_frames_the_radio_the_engine_and_the_screen():
    """The camera holds the whole out-of-band route inside the laptop in
    frame and lights it, and lights nothing in the host band."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("wifi", "csme", "panel", "windows"):
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert {"wifi", "csme", "panel"} <= set(step.region_ids)
    assert not HOST & set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_longest_stage_gets_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_the_off_beat_is_pinned_to_the_host_being_off():
    trace = simulate()
    step = STEPS["still-awake-on-ac"]
    s = trace[step.trace_cursor]
    assert s.host_state == "off" and s.out_of_band_reachable and s.on_ac
    assert "csme" in step.region_ids and not HOST & set(step.region_ids)


def test_the_limits_beat_points_at_the_modem_and_the_power():
    step = STEPS["where-it-stops"]
    assert {"wwan", "ac-adapter", "battery"} <= set(step.region_ids)


def test_the_label_beat_counts_the_cards_as_transcribed():
    """"The label on the card" says eleven of fifteen, and two $2,015 cards
    that differ only in the label (tests/test_models_catalog.py)."""
    from app.models_catalog import PLUS_CONFIGS

    step = STEPS["the-label-on-the-card"]
    assert sum(c.vpro for c in PLUS_CONFIGS) == 11 and len(PLUS_CONFIGS) == 15
    assert "11 of the 15" in step.script and "$2,015.00" in step.script
    assert "eleven" in registry()[step.script][1]
    ids = [s.id for s in TOUR.steps]
    assert ids.index("where-it-stops") < ids.index(step.id) < ids.index("nothing-shipped")


def test_beats_with_windows_down_never_light_windows():
    trace = simulate()
    for step in TOUR.steps:
        if step.trace_cursor is not None and not trace[step.trace_cursor].os_running:
            assert "windows" not in step.region_ids, step.id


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
    assert base["tour"]["steps"][0]["id"] == "two-ways-in"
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


def test_repair_endpoint_serves_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/repair?level=1").json()
    state = body["trace"][7]
    for key in ("devicesShipped", "shippedWithoutOob", "osHopsOnPath", "onAc",
                "kvmSessionOpen", "inBandReachable", "outOfBandReachable",
                "activePath", "hostState", "userActions", "elapsedMinutes"):
        assert key in state, key
    assert state["devicesShipped"] == 0 and state["shippedWithoutOob"] == 1
    assert body["shipRoundTripDays"] == 5.0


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


def test_the_answer_is_the_screen_below_the_operating_system():
    """The correct choice is the real screen at WinRE, reached below the
    operating system, as the pinned trace step describes it."""
    reg = registry()
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "screen below the operating system" in state.label
    described = reg[state.description][3]
    assert "the laptop's real screen, the WinRE menu" in described
    assert "below any operating system" in described
    assert "real screen" in right.text and "WinRE" in right.text
    assert "below any operating system" in right.text
    assert "below any operating system" in q.explanation
