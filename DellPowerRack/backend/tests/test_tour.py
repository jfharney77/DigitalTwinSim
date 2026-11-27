"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is PowerRack's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.models import SITE_KINDS
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
DOCKS = {r.id for r in ANATOMY.regions if r.kind == "dock"}
SITE = {r.id for r in ANATOMY.regions if r.kind in SITE_KINDS}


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


def test_six_to_nine_beats_boundary_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_closed_ledger():
    """The narration and the trace make the same claim at the same moment
    (compared by label): in production, and nothing cabled inside a rack on
    site."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.phase == "online"
    assert state.label == "Online: workloads running, nothing cabled inside a rack on site"
    assert state.in_rack_connections_made_on_site == 0
    assert state.connections_made_at_factory == 70 and state.connections_made_on_site == 8
    assert state.racks_online == 3


def test_the_signature_step_lights_the_whole_boundary():
    """Every dock and every site service is lit, nothing inside a rack is,
    and the camera shows all of it with every layer revealed."""
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) == DOCKS | SITE
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_factory_beats_come_before_any_site_beat():
    trace = simulate()
    locations = [trace[s.trace_cursor].location for s in TOUR.steps]
    order = ["factory", "transit", "site"]
    idx = [order.index(loc) for loc in locations]
    assert idx == sorted(idx)
    assert trace[STEPS["cabled-at-the-factory"].trace_cursor].phase == "integrate"


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["tested-as-a-unit"].trace_cursor


def test_site_beats_light_only_the_boundary():
    """Once the racks are on site, no beat lights anything inside a rack
    but a dock: the narration never points inside."""
    trace = simulate()
    for step in TOUR.steps:
        if trace[step.trace_cursor].location == "site":
            assert set(step.region_ids) <= DOCKS | SITE, step.id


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
    assert base["tour"]["steps"][0]["id"] == "three-racks-one-boundary"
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


def test_the_delivery_endpoint_serves_the_trace():
    client = TestClient(api)
    body = client.get("/api/delivery").json()
    assert len(body["trace"]) == len(simulate())
    assert body["trace"][-1]["inRackConnectionsMadeOnSite"] == 0
    assert body["introTitle"] and body["intro"]
    assert client.get("/api/delivery?level=1").json()["intro"] != body["intro"]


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


def test_the_time_claim_is_always_dells():
    """Wherever the narration gives the six and a half hours, it says whose
    figure it is."""
    client = TestClient(api)
    for level in (1, 3, 5):
        for s in client.get(f"/api/tour?level={level}").json()["tour"]["steps"]:
            text = s["script"]
            if "six and a half hours" in text or "6.5 h" in text:
                assert "Dell" in text, (level, s["id"])
