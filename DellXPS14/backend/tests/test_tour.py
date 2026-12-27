"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the XPS 14's."""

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
PCORES = {r.id for r in ANATOMY.regions if r.kind == "pcore"}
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


def test_whole_laptop_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_big_cores_asleep():
    """Narration and trace agree at the same moment: on the idle desktop
    the P-cores are asleep, having been awake one step before (boot)."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "idle"
    assert trace[i].label == "Desktop idle — the big cores sleep"
    assert trace[i].p_cores_awake == 0 and trace[i - 1].p_cores_awake == 4
    assert trace[i].foreground_cluster == "lp-island"


def test_the_signature_step_frames_the_sleeping_cores_and_the_island():
    """The camera holds every P-core and the island in frame, lights the
    island and never a P-core, at the deepest layer."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in [*PCORES, "lp-island", "ring-l3"]:
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert "lp-island" in step.region_ids
    assert not PCORES & set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_burst_beat_lights_every_p_core():
    trace = simulate()
    step = STEPS["burst-wakes-the-big-cores"]
    assert trace[step.trace_cursor].phase == "burst"
    assert trace[step.trace_cursor].p_cores_awake == 4
    assert PCORES <= set(step.region_ids)


def test_light_beats_never_light_a_p_core():
    trace = simulate()
    for step in TOUR.steps:
        if step.trace_cursor is not None and trace[step.trace_cursor].p_cores_awake == 0:
            assert not PCORES & set(step.region_ids), step.id


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["burst-wakes-the-big-cores"].trace_cursor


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
    assert base["tour"]["steps"][0]["id"] == "laptop-from-above"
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


def test_the_battery_claim_is_always_dells():
    """Any beat that quotes the 27-hour figure says whose claim it is."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if "27 h" in s["script"]:
                assert "Dell" in s["script"], (level, s["id"])


def test_day_endpoint_serves_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/day?level=1").json()
    first = body["trace"][2]
    for key in ("pCoresAwake", "eCoresAwake", "lpCoresAwake", "packageWatts",
                "batteryWhRemaining", "hoursRemaining", "foregroundCluster"):
        assert key in first, key
    assert body["batteryWhFull"] == 70.0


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


def test_the_correct_choice_is_the_zero_the_trace_reports():
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert right.text.startswith("None") and "power-gated" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "P-cores awake: 0" in state.description
    assert "the four LP E-cores carry the whole desktop" in state.description
    assert "P-cores awake reads zero" in q.explanation
