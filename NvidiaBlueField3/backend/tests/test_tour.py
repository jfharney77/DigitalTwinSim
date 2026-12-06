"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the BlueField-3 twin's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import HOST_SIDE, LONGEST_LABEL, SIGNATURE_LABEL, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
BOXES = {r.id: r for r in ANATOMY.regions}
LINK = BOXES["pcie-link"]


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


def test_the_signature_step_id_is_the_one_the_course_links():
    assert SIGNATURE_STEP_ID == "host-owned-policy-holds"


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal > steps[0].layer_reveal
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_is_the_refused_attempts():
    """Narration and trace agree at the same moment: root on the host has
    tried the five management channels and the policy has not moved."""
    trace = simulate()
    s = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert s.label == SIGNATURE_LABEL
    assert s.phase == "compromise" and s.host_hostile and s.tenant_has_root
    assert len(s.attempts) == 5 and all(a.outcome == "refused" for a in s.attempts)
    assert s.policy_changes_from_host == 0
    assert s.policy_version == trace[s.step - 1].policy_version == 1


def test_the_signature_step_lights_the_host_and_frames_the_dark_policy():
    """What is lit is the host's side and the card's host-facing edge; the
    camera also holds the DPU's operating system and the pipeline, which are
    where the policy is and which stay dark."""
    step = STEPS[SIGNATURE_STEP_ID]
    lit = set(step.region_ids)
    assert HOST_SIDE <= lit
    assert lit - HOST_SIDE == {"pcie-link", "emulated-devices"}
    cam = step.camera
    for rid in [*step.region_ids, "dpu-os", "hw-pipeline"]:
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_tour_beats_light_only_what_the_trace_lights():
    trace = simulate()
    for step in TOUR.steps:
        lit = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= lit, step.id


def test_the_longest_stage_gets_a_beat_and_lights_nothing_of_the_hosts():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["the-host-loses-its-privileges"]
    assert longest == step.trace_cursor
    assert "power cycle" in step.script and "longest" in step.script
    assert trace[longest].label == LONGEST_LABEL and not trace[longest].host_powered
    for rid in step.region_ids:
        assert BOXES[rid].x > LINK.x + LINK.w, rid


def test_the_lockdown_beat_comes_before_the_handover_beat():
    ids = list(STEPS)
    assert ids.index("the-host-loses-its-privileges") < ids.index("what-the-tenant-is-handed")
    trace = simulate()
    lock = trace[STEPS["the-host-loses-its-privileges"].trace_cursor]
    assert lock.phase == "lockdown" and lock.dpu_mode == "zero-trust"
    assert trace[STEPS["what-the-tenant-is-handed"].trace_cursor].phase == "handover"
    assert trace[STEPS["policy-arrives-out-of-band"].trace_cursor].phase == "program"
    assert trace[STEPS["packets-stay-in-hardware"].trace_cursor].phase == "fastpath"


def test_the_limits_beat_follows_the_signature_and_names_the_mode_and_the_cve():
    ids = list(STEPS)
    assert ids.index("what-the-boundary-does-not-promise") == ids.index(SIGNATURE_STEP_ID) + 1
    trace = simulate()
    step = STEPS["what-the-boundary-does-not-promise"]
    assert trace[step.trace_cursor].phase == "limits"
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        script = next(s["script"] for s in body["tour"]["steps"] if s["id"] == step.id)
        assert "CVE-2026-65094" in script, level
    assert "Zero Trust mode" in step.script and "NVIDIA" in step.script


def test_the_signature_script_says_which_mode_the_zero_belongs_to():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        script = next(s["script"] for s in body["tour"]["steps"] if s["id"] == SIGNATURE_STEP_ID)
        low = script.lower()
        assert "zero trust" in low or "restricted" in low, level
        assert "3" in script or "three" in low, level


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
    assert base["tour"]["steps"][0]["id"] == "two-computers-one-server"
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


def test_tenant_endpoint_serves_the_hero_counters_and_the_ledgers():
    client = TestClient(api)
    body = client.get("/api/tenant?level=1").json()
    state = body["trace"][9]
    for key in ("hostCoresSpentOnInfrastructure", "policyChangesFromHost",
                "hostAttemptsTotal", "hostReadsOfDpuState", "hostCores",
                "hostCoresForTenant", "dpuArmCoresBusy", "policyRules",
                "policyVersion", "policyChangesFromOperator", "packetsFromHost",
                "packetsForwarded", "packetsDropped", "packetsViaArm",
                "packetsInHardware", "flowsOffloaded", "dpuMode", "dpuUp",
                "hostPowered", "tenantHasRoot", "hostHostile", "quarantined",
                "elapsedMs", "cycleCost", "activeRegions", "tasks", "attempts",
                "batches"):
        assert key in state, key
    assert state["hostCoresSpentOnInfrastructure"] == 0
    assert state["policyChangesFromHost"] == 0 and state["hostAttemptsTotal"] == 5
    assert {"regionId", "cores"} <= set(state["tasks"][0])
    assert {"channel", "effect", "outcome"} <= set(state["attempts"][0])
    assert {"count", "path", "verdict"} <= set(body["trace"][7]["batches"][0])
    assert body["hostCores"] == 64 and body["dpuArmCores"] == 16
    assert [m["id"] for m in body["modes"]] == ["zero-trust", "dpu", "nic"]
    assert {"armCores", "attemptsMade", "policyChangesFromHost",
            "hostCoresSpentOnInfrastructure", "hostReadsOfDpuState"} <= set(body["modes"][0])
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/tenant?level=9").status_code == 422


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


def test_the_answer_is_the_refusal_the_trace_counts():
    """The correct choice says none of the five; the pinned step is the one
    whose label says all five are refused."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert right.text.startswith("None of the five")
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.label == SIGNATURE_LABEL
    assert "all five are refused" in state.label
    assert "five made, five refused" in q.explanation
