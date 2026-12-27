"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the S5448F-ON pair's."""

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
LEAVES = {r.id for r in ANATOMY.regions if r.kind == "leaf"}
BONDS = {r.id for r in ANATOMY.regions if r.kind == "bond"}
SERVERS = {r.id for r in ANATOMY.regions if r.kind == "server"}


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


def test_the_signature_step_pins_the_reload_with_no_bond_down():
    """The narration and the trace say the same thing at the same moment:
    leaf B is away, every bond has one member, and none is down."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "Leaf B reloads; every bond drops to one member"
    assert state.phase == "reload"
    assert state.bonds_down == 0 and state.bonds_up == 48
    assert state.bond_members_up == 1
    assert "leaf-b" not in state.leaves_up
    assert state.single_switch_servers_down == 48
    # The beat lights the surviving leaf, the logical switch and every bond
    # and server — and not the leaf that is away.
    lit = set(step.region_ids)
    assert {"leaf-a", "logical-switch"} | BONDS | SERVERS <= lit
    assert "leaf-b" not in lit
    assert lit <= set(state.active_regions)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_signature_frames_both_leaves_and_everything_it_lights():
    """The camera holds the dark leaf as well as the lit one: the point of
    the beat is the box that is missing."""
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = STEPS[SIGNATURE_STEP_ID].camera
    for rid in [*STEPS[SIGNATURE_STEP_ID].region_ids, "leaf-b"]:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["the-long-half"].trace_cursor
    assert trace[longest].phase == "reload"
    assert trace[longest].capacity_percent == 50


def test_the_delay_restore_beat_is_up_but_not_forwarding():
    trace = simulate()
    state = trace[STEPS["wait-before-returning"].trace_cursor]
    assert state.phase == "rejoin"
    assert set(state.leaves_up) == LEAVES and state.leaves_forwarding == ["leaf-a"]


def test_the_identity_beat_is_where_the_pair_forms():
    trace = simulate()
    i = STEPS["one-shared-identity"].trace_cursor
    assert trace[i].pair_formed and not trace[i - 1].pair_formed
    assert "logical-switch" in STEPS["one-shared-identity"].region_ids


def test_no_beat_lights_a_region_the_trace_step_does_not():
    """The tour never spotlights something the engine says is dark at the
    step it pins (the opening beat lights nothing)."""
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_bonds_and_servers_are_lit_as_sets():
    for step in TOUR.steps:
        for group in (BONDS, SERVERS):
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
    assert base["tour"]["steps"][0]["id"] == "two-boxes-two-cables"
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


def test_the_cost_is_stated_wherever_the_claim_is():
    """No bond down is never narrated without its price: the signature
    script names the lost capacity at every authored level."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        sig = next(s for s in body["tour"]["steps"] if s["id"] == SIGNATURE_STEP_ID)
        assert "half" in sig["script"] or "50%" in sig["script"], level


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/pair?level=5").json()
    assert body["arithmetic"]["switchFabricGbps"] == 16_000
    assert all(s["bondsDown"] == 0 for s in body["trace"])
    assert body["introTitle"] and body["intro"]
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path


# --- the question (spec 29) -------------------------------------------------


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


def test_the_answer_is_the_claim_the_signature_step_makes():
    """The correct choice says every bond stays up on one member at half
    capacity; the trace step the signature beat pins counts exactly that."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "All 48 stay up on one member" in right.text and "50%" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.bonds_up == 48 and state.bonds_down == 0
    assert state.bond_members_up == 1
    assert "bonds down is zero" in q.explanation
    assert "50% capacity" in STEPS[SIGNATURE_STEP_ID].script
