"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the S5224F-ON pair's."""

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
SERVERS = {r.id for r in ANATOMY.regions if r.kind == "server"}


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


def test_the_signature_step_is_the_pair_link_step():
    """The narration and the trace say the same thing at the same moment:
    two of the four uplink ports go to the pair link, and 1.5:1 becomes 3:1."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.label == "The pair link takes 2 of the 4 uplink ports per switch: 3:1"
    assert state.phase == "vlt"
    assert (state.down_gbps, state.uplink_gbps, state.oversub) == (600, 200, 3.0)
    assert trace[i - 1].oversub == 1.5
    assert state.uplink_roles_a == state.uplink_roles_b == ["spine", "spine", "vlti", "vlti"]
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "200 Gb/s" in script and "3:1" in script and "1.5:1" in script
    assert "vlt-link" in STEPS[SIGNATURE_STEP_ID].region_ids


def test_the_faceplate_beat_pins_the_standalone_step():
    state = simulate()[STEPS["count-the-way-out"].trace_cursor]
    assert state.phase == "ports" and state.oversub == 1.5
    script = STEPS["count-the-way-out"].script
    assert "600" in script and "400" in script and "1.5:1" in script


def test_the_reload_beat_pins_the_reload_step():
    step = STEPS["one-switch-reloads"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "reload"
    assert state.servers_down == 0 and state.single_switch_servers_down == 24
    assert state.rack_uplink_gbps == 200 and f"{state.rack_uplink_gbps} Gb/s" in step.script
    assert "switch-b" not in step.region_ids


def test_the_rack_uplink_beat_quotes_the_trace():
    state = simulate()[STEPS["no-more-way-out-than-one-switch"].trace_cursor]
    assert state.phase == "serve" and state.rack_uplink_gbps == 400
    assert "400" in STEPS["no-more-way-out-than-one-switch"].script


def test_no_beat_lights_a_region_the_trace_step_does_not():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_servers_are_lit_as_a_set():
    for step in TOUR.steps:
        lit = SERVERS & set(step.region_ids)
        assert not lit or lit == SERVERS, step.id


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
    assert "3:1" in right.text
    reg = registry()
    q = asking[0].question
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        assert {1, 3, 5} <= set(reg[text]), text


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "two-at-the-top"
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
    body = client.get("/api/pair?level=5").json()
    assert body["arithmetic"]["portSumGbps"] == 1_000
    assert all(s["serversDown"] == 0 for s in body["trace"])
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels", "/api/scenarios"):
        assert client.get(path).status_code == 200, path
