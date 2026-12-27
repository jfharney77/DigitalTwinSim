"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the gateway's."""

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
BOXES = {r.id: r for r in ANATOMY.regions}
DELL = {r.id for r in ANATOMY.regions if r.zone == "dell"}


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
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0
    assert (steps[-1].camera.w, steps[-1].camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_pins_the_tunnel():
    """Narration and trace agree at the same moment: a session has just
    been opened, by a connection the gateway dialled, after an approval."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].label == "Tunnel — the gateway dials out to the relay Dell named"
    assert trace[i].sessions_opened == 1 and trace[i - 1].sessions_opened == 0
    assert "session-out" in trace[i].active_flows
    assert trace[i].inbound_connections_from_dell == 0
    assert trace[i].sessions_without_policy_approval == 0


def test_the_signature_step_frames_both_sides_of_the_firewall():
    """The camera holds the gateway's proxy, the firewall and the relay in
    one frame, and all three are lit."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("gw-remote", "gas", "engineer"):
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
        assert rid in step.region_ids
    assert "firewall" in step.region_ids
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["the-customer-decides"]
    assert longest == step.trace_cursor
    assert not DELL & set(step.region_ids), "the decision is the customer's"


def test_beats_light_only_what_the_trace_lights():
    """A beat may light fewer regions than its trace step, never others."""
    trace = simulate()
    for step in TOUR.steps:
        lit = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= lit, (step.id, set(step.region_ids) - lit)


def test_no_dell_region_is_lit_while_the_alert_is_still_indoors():
    assert not DELL & set(STEPS["the-alert-stays-inside"].region_ids)


def test_the_firewall_is_lit_only_on_beats_where_something_crosses():
    trace = simulate()
    flows = {f.id: f for f in ANATOMY.flows}
    zone = {r.id: r.zone for r in ANATOMY.regions}
    for step in TOUR.steps:
        if "firewall" in step.region_ids:
            crossing = [f for f in trace[step.trace_cursor].active_flows
                        if zone[flows[f].target] == "dell" and zone[flows[f].source] != "dell"]
            assert crossing, step.id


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
    assert base["tour"]["steps"][0]["id"] == "inside-and-outside"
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


def test_the_direction_claim_is_always_dells():
    """At the standard level and above, the beat that states the
    never-inbound claim says whose claim it is."""
    assert "Dell states" in STEPS[SIGNATURE_STEP_ID].script


def test_the_policy_beat_says_policy_manager_is_optional():
    reg = registry()
    for text in reg[STEPS["the-customer-decides"].script].values():
        assert "optional" in text


def test_support_endpoint_serves_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/support?level=1").json()
    tunnel = body["trace"][9]
    for key in ("inboundConnectionsFromDell", "inboundFirewallPortsOpened",
                "outboundConnectionsOpen", "outboundPortsUsed",
                "sessionsWithoutPolicyApproval", "sessionsOpened",
                "approvalWaitMinutes", "auditRecords", "activeFlows"):
        assert key in tunnel, key
    assert tunnel["outboundConnectionsOpen"] == 2 and tunnel["sessionsOpened"] == 1
    assert all(s["inboundConnectionsFromDell"] == 0 for s in body["trace"])
    assert body["introTitle"].strip() and body["intro"].strip()
    assert client.get("/api/health").status_code == 200


# --- the question before the signature beat (spec 29) -------------------------

def _asking():
    asking = [s for s in TOUR.steps if s.question is not None]
    assert len(asking) == 1, [s.id for s in asking]
    return asking[0]


def test_the_question_sits_on_the_beat_before_the_signature_step():
    """So the signature beat is the answer the reader just committed to."""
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
        assert q["prompt"].strip() and q["explanation"].strip()
        seen[level] = q
    assert seen[3]["prompt"] == _asking().question.prompt
    assert seen[1] != seen[3] != seen[5]


def test_the_answer_is_the_claim_the_signature_step_makes():
    """The correct choice says, at every level, what the trace step pinned by
    the signature beat says; no wrong choice does."""
    from app.engine import simulate as _simulate

    reg = registry()
    q = _asking().question
    keywords = ['gateway connects out', 'gateway dials out']
    right = next(c for c in q.choices if c.correct)
    for text in reg[right.text].values():
        assert any(k in text.lower() for k in keywords), text
    for wrong in (c for c in q.choices if not c.correct):
        for text in reg[wrong.text].values():
            assert not any(k in text.lower() for k in keywords), text
    signature = next(s for s in TOUR.steps if s.id == SIGNATURE_STEP_ID)
    pinned = _simulate()[signature.trace_cursor]
    assert "always initiated by the gateway" in pinned.description
