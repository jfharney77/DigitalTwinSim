"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is SafeBIOS's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.models import DEVICE_KINDS, FIRMWARE_KINDS, OFF_HOST_KINDS
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
KIND = {r.id: r.kind for r in ANATOMY.regions}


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


def test_six_to_nine_beats_exterior_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_layers_peel_from_outside_to_below_the_os():
    layers = layer_map(ANATOMY)
    for rid, layer in layers.items():
        if KIND[rid] in FIRMWARE_KINDS:
            assert layer == 2, rid
        elif KIND[rid] in OFF_HOST_KINDS | {"link", "os"}:
            assert layer == 0, rid
        else:
            assert layer == 1, rid


def test_the_signature_step_pins_the_failed_comparison_with_the_report_green():
    """The narration and the trace say the same thing at the same moment:
    the off-host verdict becomes a fail here, it was a pass one step before,
    the firmware's own report is still healthy, and the alteration is real."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "mismatch"
    assert state.label == "The comparison fails, off the device"
    assert state.off_host_verdict == "fail" and trace[i - 1].off_host_verdict == "pass"
    assert state.local_self_report == "healthy"
    assert state.tampered_bytes > 0
    assert state.verdicts_decided_on_host == 0 and state.verdict_decided_by == "verifier"


def test_the_signature_step_lights_both_sides_of_the_edge_and_frames_them():
    """The beat shows the two answers together: the image and its own check
    on the device, the reference and the comparison off it, and the edge
    between."""
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) == {
        "bios-image", "self-check", "device-edge", "known-good", "verifier",
    }
    kinds = {KIND[r] for r in step.region_ids}
    assert kinds & DEVICE_KINDS and kinds & OFF_HOST_KINDS and "link" in kinds
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    beat = STEPS["green-and-wrong"]
    assert longest == beat.trace_cursor
    assert set(beat.region_ids) == set(trace[longest].active_regions)
    assert "self-check" in beat.region_ids


def test_the_clean_comparison_beat_lights_only_off_host_regions():
    trace = simulate()
    beat = STEPS["the-reference-lives-elsewhere"]
    state = trace[beat.trace_cursor]
    assert state.phase == "compare" and state.off_host_verdict == "pass"
    assert set(beat.region_ids) == set(state.active_regions) == {"known-good", "verifier"}
    assert {KIND[r] for r in beat.region_ids} <= OFF_HOST_KINDS


def test_the_capture_beat_matches_the_trace():
    trace = simulate()
    beat = STEPS["keep-the-evidence"]
    state = trace[beat.trace_cursor]
    assert state.phase == "capture" and state.images_captured == 1
    assert set(beat.region_ids) == set(state.active_regions)


def test_no_beat_lights_the_console_before_the_alert():
    trace = simulate()
    for step in TOUR.steps:
        if "fleet-console" in step.region_ids:
            assert trace[step.trace_cursor].console_alerts == 1, step.id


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
    assert base["tour"]["steps"][0]["id"] == "a-pc-and-its-judge"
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
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_the_tour_is_honest_about_where_the_measurement_is_taken():
    """The measuring beat says, at every authored level, that the
    measurement happens on the device."""
    client = TestClient(api)
    for level, phrase in ((1, "on the laptop"), (3, "on the host"), (5, "on-host")):
        body = client.get(f"/api/tour?level={level}").json()
        beat = next(s for s in body["tour"]["steps"] if s["id"] == "a-fingerprint-is-taken")
        assert phrase in beat["script"], (level, beat["script"])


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


def test_the_answer_is_the_off_host_fail_beside_a_healthy_self_report():
    """The correct choice holds both halves the pinned trace step holds: an
    off-host fail while the local self-report still reads healthy."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.off_host_verdict == "fail"
    assert state.local_self_report == "healthy"
    assert state.verdicts_decided_on_host == 0
    assert right.text.startswith("A fail, decided in Dell's cloud")
    assert "still reads healthy" in right.text
    for text in registry()[q.explanation].values():
        assert "fail" in text and "healthy" in text and "zero" in text
