"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the SN6600-LD's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY, HEAT_KINDS
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
SWITCHES = {r.id for r in ANATOMY.regions if r.kind == "switch"}
MANIFOLDS = {r.id for r in ANATOMY.regions if r.kind == "manifold"}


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
    for step in (steps[0], steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_pins_the_heat_ledger():
    """The narration and the trace say the same thing at the same moment:
    full load, all of it in liquid, none in air, no fans."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "Line rate: 26.4 kW in, 26.4 kW out in coolant, none to air"
    assert state.phase == "traffic"
    assert state.liquid_watts == state.it_watts == 26_400
    assert state.air_watts == 0 and state.fans_in_rack == 0
    heat = {r.id for r in ANATOMY.regions if r.kind in HEAT_KINDS}
    assert heat | {"coldplate", "uqd"} <= set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    for needle in ("26,400", "0 W to air", "0 fans"):
        assert needle in step.script, needle


def test_the_signature_frames_the_opened_switch():
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = STEPS[SIGNATURE_STEP_ID].camera
    for rid in STEPS[SIGNATURE_STEP_ID].region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["flood-before-power"].trace_cursor
    assert trace[longest].phase == "fill"
    durations = {s.id: s.duration_ms for s in TOUR.steps}
    assert durations["flood-before-power"] >= max(
        d for sid, d in durations.items() if sid != SIGNATURE_STEP_ID
    )


def test_the_tour_follows_coolant_then_power_then_links():
    """The beats are in the order the lesson is: the gate beat still has no
    watts, the power beat has watts and no links, the links beat has both."""
    trace = simulate()
    gate = trace[STEPS["flow-is-the-gate"].trace_cursor]
    power = trace[STEPS["power-arrives-on-a-bar"].trace_cursor]
    links = trace[STEPS["links-come-last"].trace_cursor]
    assert gate.flow_lpm == 45.6 and gate.it_watts == 0 and gate.links_up == 0
    assert power.it_watts > 0 and power.links_up == 0
    assert links.links_up == 1024
    assert "busbar" not in STEPS["flow-is-the-gate"].region_ids
    assert "busbar" in STEPS["power-arrives-on-a-bar"].region_ids


def test_switches_and_manifolds_are_lit_as_sets():
    for step in TOUR.steps:
        for group in (SWITCHES, MANIFOLDS):
            lit = group & set(step.region_ids)
            assert not lit or lit == group, step.id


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
    assert base["tour"]["steps"][0]["id"] == "a-rack-with-no-fans"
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
    """A beat never spotlights something the camera cannot see: at least a
    fifth of every lit region sits inside the frame."""
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_availability_is_never_stated_as_shipping():
    """Dell stated September 2026; the twin has not confirmed shipment, and
    the closing beat says so at every level."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        last = body["tour"]["steps"][-1]["script"]
        assert "2026" in last, level
        assert any(w in last for w in ("cannot tell", "not confirmed", "unconfirmed")), level


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/bringup?level=5").json()
    assert body["arithmetic"]["rackTbps"] == 819.2
    assert body["arithmetic"]["fanUnitsPerSwitch"] == 0
    final = body["trace"][-1]
    assert final["airWatts"] == 0 and final["fansInRack"] == 0
    assert final["liquidWatts"] == final["itWatts"] == 26_400
    assert final["linksUp"] == 1024 and final["coolantRiseC"] == 8.7
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path
