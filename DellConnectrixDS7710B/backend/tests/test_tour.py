"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the DS-7710B's."""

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


def test_the_signature_step_is_the_unit_failure_with_no_host_pathless():
    """The narration and the trace make the same claim at the same moment."""
    step = STEPS[SIGNATURE_STEP_ID]
    state = simulate()[step.trace_cursor]
    assert state.label == "Switch A's power-and-fan unit fails, and switch A stops"
    assert state.phase == "unitfail"
    assert state.hosts_without_a_path == 0 and state.hosts_without_a_path_one_switch == 7
    assert "switch-a" not in step.region_ids and "unit-a" in step.region_ids
    assert "Hosts without a path: 0" in step.script


def test_the_licence_beats_pin_grow_and_pod():
    trace = simulate()
    grow = trace[STEPS["cabled-is-not-licensed"].trace_cursor]
    pod = trace[STEPS["a-kit-lights-the-port"].trace_cursor]
    assert grow.phase == "grow" and 9 not in grow.online_ports_a
    assert pod.phase == "pod" and 9 in pod.online_ports_a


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
    q = asking[0].question
    right = next(c for c in q.choices if c.correct)
    assert right.text.startswith("None")
    reg = registry()
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        assert {1, 3, 5} <= set(reg[text]), text


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "two-switches-kept-apart"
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
    body = client.get("/api/fabric?level=5").json()
    assert all(s["hostsWithoutAPath"] == 0 for s in body["trace"])
    assert body["arithmetic"]["basePorts"] == 8
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path
