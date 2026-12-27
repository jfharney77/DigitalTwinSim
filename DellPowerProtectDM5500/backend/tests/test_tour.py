"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the DM5500's."""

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


def _state(step_id):
    return simulate()[STEPS[step_id].trace_cursor]


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
        module=app.tour, public_dir=PUBLIC,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_whole_map_first_and_last():
    for step in (TOUR.steps[0], TOUR.steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_is_the_cache_step():
    """The narration and the trace say the same thing at the same moment:
    the SSD goes into slot 3, no capacity moves, and the rest waits for it."""
    assert SIGNATURE_STEP_ID == "cache-before-the-25th-terabyte"
    step, state = STEPS[SIGNATURE_STEP_ID], _state(SIGNATURE_STEP_ID)
    assert state.label == "Slot 3 gets a cache SSD first; the allowance stays at 24 TB"
    assert state.phase == "cache" and state.slot_three_filled
    assert (state.raw_tb, state.allowed_tb, state.licensed_tb) == (96, 24, 24)
    assert "96 TB" in step.script and "nothing moved" in step.script and "slot 3" in step.script
    assert set(step.region_ids) == {"cache-slot-2", "cache-slot-3"}


def test_the_other_beats_pin_the_steps_they_describe():
    day_one = _state("twelve-for-ninety-days")
    assert (day_one.raw_tb, day_one.allowed_tb, day_one.licensed_tb) == (96, 24, 12)
    assert "96 TB fitted, 24 allowed, 12 licensed" in STEPS["twelve-for-ninety-days"].script
    full = _state("full-at-a-quarter")
    assert full.stored_tb == full.licensed_tb == full.allowed_tb == 24
    three = _state("three-sizes-on-one-day")
    assert (three.raw_tb, three.allowed_tb, three.licensed_tb) == (216, 96, 24)
    assert "216 TB fitted, 96 TB allowed, 24 TB licensed" in STEPS["three-sizes-on-one-day"].script
    enc = _state("a-full-enclosure-or-none")
    assert (enc.enclosures, enc.raw_tb, enc.allowed_tb, enc.cache_tb) == (1, 312, 144, 5.76)
    last = _state("a-last-step-of-sixteen")
    assert last.last_step_tb == 16 and last.steps_bought == [204, 216, 228, 240, 256]
    end = _state("the-largest-it-gets")
    assert (end.raw_tb, end.allowed_tb, end.licensed_tb, end.cloud_tier_tb) == (504, 256, 256, 512)


def test_no_beat_lights_a_region_the_trace_step_does_not():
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


def _overlap(cam, r) -> float:
    w = min(cam.x + cam.w, r.x + r.w) - max(cam.x, r.x)
    h = min(cam.y + cam.h, r.y + r.h) - max(cam.y, r.y)
    return max(w, 0) * max(h, 0)


def test_every_lit_region_is_on_camera():
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= r.w * r.h - 1e-6, (step.id, rid)


def test_the_question_is_answered_by_the_signature_step():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1
    ids = [s.id for s in TOUR.steps]
    assert ids.index(asking[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    q = asking[0].question
    assert "slot 3" in next(c for c in q.choices if c.correct).text
    reg = registry()
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        assert {1, 3, 5} <= set(reg[text]), text


def test_the_second_layer_is_what_no_capacity_counts():
    layers = layer_map(ANATOMY)
    assert {rid for rid, n in layers.items() if n == 1} == {
        "boot", "cache-slot-2", "cache-slot-3", "internal",
    }


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "how-big-is-it"
    assert set(base["layers"]) == {r.id for r in ANATOMY.regions}
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels", "/api/scenarios",
                 "/api/capacity?level=5"):
        assert client.get(path).status_code == 200, path
