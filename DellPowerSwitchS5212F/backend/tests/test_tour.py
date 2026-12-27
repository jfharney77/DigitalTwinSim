"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the S5212F-ON pair's."""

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


def test_the_signature_step_is_the_one_to_one_step():
    """The narration and the trace say the same thing at the same moment:
    one switch, 300 down, 300 up, 1:1, computed."""
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.label == "One switch alone: 300 Gb/s down, 300 Gb/s up, 1:1"
    assert state.phase == "ports"
    assert state.oversubscription == 1.0 and state.down_gbps == state.up_gbps == 300
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "300" in script and "1:1" in script


def test_the_fan_beat_pins_the_fail_step():
    step = STEPS["the-whole-switch-is-the-part"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "fail"
    assert state.servers_down == 0 and state.single_switch_servers_down == 12
    assert "switch-b" not in step.region_ids and "power-b" in step.region_ids


def test_the_pair_link_beat_is_where_the_ratio_moves():
    i = STEPS["the-pair-link-spends-uplink"].trace_cursor
    trace = simulate()
    assert trace[i].oversubscription == 1.5 and trace[i - 1].oversubscription == 1.0
    assert "vlt-link" in STEPS["the-pair-link-spends-uplink"].region_ids


def test_the_burst_beat_quotes_the_trace():
    state = simulate()[STEPS["a-burst-into-one-port"].trace_cursor]
    assert state.phase == "burst"
    script = STEPS["a-burst-into-one-port"].script
    assert f"{state.buffer_used_mb:g} MB" in script and f"{state.burst_absorb_ms}" in script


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
    assert "1:1" in right.text
    reg = registry()
    q = asking[0].question
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        assert {1, 3, 5} <= set(reg[text]), text


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "two-in-one-tray"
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
    assert body["arithmetic"]["portCapacityGbps"] == 1_200
    assert all(s["serversDown"] == 0 for s in body["trace"])
    wide = client.get("/api/pair?link_ports=2").json()
    assert wide["trace"][4]["oversubscription"] == 3.0
    assert client.get("/api/pair?link_ports=3").status_code == 422
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path
