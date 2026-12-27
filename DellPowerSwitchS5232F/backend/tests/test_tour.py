"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the S5232F-ON row's."""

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


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
        module=app.tour, public_dir=PUBLIC,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_whole_map_first_and_last():
    steps = TOUR.steps
    for step in (steps[0], steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_is_the_cable_step():
    """The narration and the trace say the same thing at the same moment:
    sixteen leaves fill both spines' ports."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "16 leaves cabled: all 32 ports on each spine are used"
    assert state.phase == "cable"
    assert (state.leaves, state.spine_ports_used, state.spine_ports_free) == (16, 32, 0)
    assert "16 leaves" in step.script and "all 32 ports" in step.script and "768" in step.script
    assert {"spine-a", "spine-b", "pair-01", "pair-08"} <= set(step.region_ids)


def test_the_ratio_beat_pins_the_serve_step():
    step = STEPS["three-to-one"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "serve" and state.leaf_ratio == "3:1"
    assert "1,200 Gb/s" in step.script and "400 Gb/s" in step.script and "3:1" in step.script


def test_the_reload_beat_pins_the_reload():
    step = STEPS["half-goes-with-one-spine"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "reload" and (state.leaf_uplink_gbps, state.leaf_ratio) == (200, "6:1")
    assert "200 Gb/s" in step.script and "6:1" in step.script and "50%" in step.script
    assert "768" in step.script and "spine-b" not in step.region_ids


def test_the_four_spine_beat_pins_the_failure():
    step = STEPS["a-quarter-not-a-half"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "fail" and (state.leaves, state.leaf_uplink_gbps, state.leaf_ratio) == (32, 300, "4:1")
    assert "32 leaves" in step.script and "4:1" in step.script and "25%" in step.script
    assert "spine-c" not in step.region_ids


def test_the_last_beat_carries_all_three_packet_rates():
    step = STEPS["three-packet-rates"]
    assert simulate()[step.trace_cursor].phase == "steady"
    for figure in ("4.8", "2.4", "1.5 Bpps", "4.76 Bpps", "unresolved"):
        assert figure in step.script, figure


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
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_the_question_is_answered_by_the_signature_step():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1
    ids = [s.id for s in TOUR.steps]
    assert ids.index(asking[0].id) == ids.index(SIGNATURE_STEP_ID) - 1
    right = next(c for c in asking[0].question.choices if c.correct)
    assert right.text.startswith("16:")
    reg = registry()
    q = asking[0].question
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        assert {1, 3, 5} <= set(reg[text]), text


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "a-row-as-a-network"
    assert set(base["layers"]) == {r.id for r in ANATOMY.regions}
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]
    assert max(layer_map(ANATOMY).values()) == 1


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/row?level=5").json()
    assert body["arithmetic"]["portSumGbps"] == 3220
    assert all(s["serverPortsCutOff"] == 0 for s in body["trace"])
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path
