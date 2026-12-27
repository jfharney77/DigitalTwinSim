"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the N2248PX-ON closet's."""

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
DEVICES = {r.id for r in ANATOMY.regions if r.kind == "pd"}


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


def test_the_signature_step_is_the_move_to_240_volts():
    """The narration and the trace say the same thing at the same moment:
    the same two supplies, a different outlet, 1,479 W becomes 2,160 W."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert SIGNATURE_STEP_ID == "outlet-sets-the-budget"
    assert state.label == "Moved to 240 V: the same two supplies give 2,160 W, not 1,479 W"
    assert state.phase == "high-line"
    assert (trace[i - 1].poe_budget_w, state.poe_budget_w) == (1_479, 2_160)
    assert (trace[i - 1].line_voltage, state.line_voltage) == (120, 240)
    assert trace[i - 1].supplies_installed == state.supplies_installed == 2
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "1,479 W" in script and "2,160 W" in script and "240 V" in script
    assert {"outlet", "poe-system"} <= set(STEPS[SIGNATURE_STEP_ID].region_ids)


def test_the_first_budget_beat_pins_the_boot_step():
    step = STEPS["one-supply-on-120"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "boot" and state.poe_budget_w == 624
    assert "624 W" in step.script and "950 W" in step.script and "326 W" in step.script


def test_the_plug_beat_quotes_the_trace_and_dells_own_count():
    step = STEPS["ten-of-thirty-two"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "plug" and (state.ports_powered, state.ports_denied) == (10, 22)
    assert "1,380 W" in step.script and "9 x 60 W" in step.script


def test_the_supply_loss_beat_pins_the_shed_step():
    step = STEPS["which-ports-go-dark"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "supply-lost" and state.ports_shed == 27
    assert "1,274 W" in step.script and "886 W" in step.script and "900 W" in step.script
    assert "supply-2" not in step.region_ids and "assumption" in step.script


def test_no_beat_lights_a_region_the_trace_step_does_not():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_devices_are_lit_as_a_set():
    for step in TOUR.steps:
        lit = DEVICES & set(step.region_ids)
        assert not lit or lit == DEVICES, step.id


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
    assert "2,160 W" in right.text
    reg = registry()
    q = asking[0].question
    for text in [q.prompt, q.explanation, *(c.text for c in q.choices)]:
        assert {1, 3, 5} <= set(reg[text]), text


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "one-switch-in-a-closet"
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
    body = client.get("/api/outlet?level=5").json()
    assert body["arithmetic"]["portSumW"] == 2_160
    assert all(s["reservedOverBudgetW"] == 0 for s in body["trace"])
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels", "/api/scenarios"):
        assert client.get(path).status_code == 200, path
