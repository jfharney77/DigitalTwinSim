"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is SafeID's."""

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
LINK = BOXES["usb-link"]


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
    # Ten since DCI-290 added the policy beat; the shared 2-6 minute bound
    # still holds (assert_tour_invariants).
    assert 6 <= len(steps) <= 10
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal > steps[0].layer_reveal
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_is_the_match():
    """Narration and trace agree at the same moment: the comparison is being
    made inside the chip and nothing is crossing the link."""
    trace = simulate()
    s = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert s.phase == "match"
    assert s.label == "Matched inside the chip, against a template that never leaves"
    assert s.crossings == [] and s.credential_bytes_on_host == 0


def test_the_signature_step_lights_only_the_chips_side_and_frames_the_dark_link():
    step = STEPS[SIGNATURE_STEP_ID]
    for rid in step.region_ids:
        assert BOXES[rid].x > LINK.x + LINK.w, rid
    assert set(step.region_ids) == {
        "fingerprint-reader", "secure-processor", "cv-firmware", "secure-store",
    }
    assert "usb-link" not in step.region_ids
    cam = step.camera
    for rid in [*step.region_ids, "usb-link"]:
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_tour_beats_light_only_what_the_trace_lights():
    trace = simulate()
    for step in TOUR.steps:
        lit = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= lit, step.id


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["malware-reads-everything-it-can"].trace_cursor
    assert trace[longest].host_compromised


def test_the_revault_beat_follows_the_compromise_and_names_its_sources():
    ids = list(STEPS)
    assert ids.index("what-the-wall-does-not-promise") == ids.index("malware-reads-everything-it-can") + 1
    trace = simulate()
    step = STEPS["what-the-wall-does-not-promise"]
    assert trace[step.trace_cursor].phase == "limits"
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        script = next(s["script"] for s in body["tour"]["steps"] if s["id"] == step.id)
        assert "ReVault" in script, level
    assert "Cisco Talos" in step.script and "DSA-2025-053" in step.script


def test_the_tpm_beat_is_pinned_to_the_tpm_step():
    trace = simulate()
    s = trace[STEPS["the-key-lives-in-the-tpm"].trace_cursor]
    assert s.credential_bytes_in_tpm > 0 and trace[s.step - 1].credential_bytes_in_tpm == 0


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
    assert base["tour"]["steps"][0]["id"] == "two-sides-of-one-boundary"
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


def test_signin_endpoint_serves_the_hero_counter_and_the_ledger():
    client = TestClient(api)
    body = client.get("/api/signin?level=1").json()
    state = body["trace"][6]
    for key in ("credentialBytesOnHost", "credentialBytesCrossedToHost",
                "credentialBytesInVault", "credentialBytesInTpm",
                "referenceBytesOnHost", "sessionBytesOnHost", "templatesEnrolled",
                "handlesOnHost", "matchResult", "signedIn", "hostCompromised",
                "malwareReadGb", "credentialBytesFound", "elapsedMs", "cycleCost",
                "activeRegions", "holdings", "crossings"):
        assert key in state, key
    assert state["credentialBytesOnHost"] == 0
    assert {"regionId", "sizeBytes", "klass"} <= set(state["holdings"][0])
    assert {"direction", "sizeBytes"} <= set(body["trace"][1]["crossings"][0])
    assert body["hostMemoryGb"] == 32.0 and body["hostDriveGb"] == 512.0
    assert [d["id"] for d in body["designs"]] == [
        "controlvault", "host-matched", "controlvault-unpatched",
    ]
    assert {"templateRegion", "matcherRegion", "credentialBytesOnHost"} <= set(body["designs"][0])
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/signin?level=9").status_code == 422


# --- The question (spec 29) -------------------------------------------------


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


def test_the_correct_choice_is_where_the_match_step_keeps_the_template():
    """Matched on the chip, from the credential store, with nothing crossing
    and nothing on the host: the pinned step's own ledger."""
    q = _asking().question
    correct = next(c for c in q.choices if c.correct)
    assert "credential store" in correct.text
    step = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "credential store" in step.description
    assert not step.crossings
    assert step.credential_bytes_on_host == 0
    assert "secure-store" in step.active_regions and "usb-link" not in step.active_regions


# --- The policy beat (DCI-290) ---------------------------------------------


def test_the_policy_beat_follows_the_answer_and_quotes_the_biometrics_model():
    """After the chip's answer comes back, before the compromise; every figure
    in the script is the biometrics module's own."""
    from app.biometrics import (
        DEFAULT_SENSOR, DEFAULT_TRIES, impostor_accept, one_in, pin_guess, sensor,
    )

    ids = list(STEPS)
    step = STEPS["yes-to-the-wrong-finger"]
    assert ids.index(step.id) == ids.index("only-an-answer-comes-back") + 1
    assert ids.index(step.id) < ids.index("malware-reads-everything-it-can")
    assert simulate()[step.trace_cursor].phase == "assert"
    far = sensor(DEFAULT_SENSOR).far_limit
    assert DEFAULT_SENSOR == "small" and DEFAULT_TRIES == 5
    assert far == 0.00002
    assert round(one_in(impostor_accept(far, 2, DEFAULT_TRIES)), -1) == 5000
    assert round(one_in(impostor_accept(far, 10, DEFAULT_TRIES))) == 1000
    assert one_in(pin_guess(4, DEFAULT_TRIES)) == 2000
    for text in ("0.002 %", "1 in 5,000", "1 in 1,000", "1 in 2,000", "Fingers and tries"):
        assert text in step.script, text
    assert step.script.startswith(
        "The chip keeps the template safe. How often it says yes to the wrong "
        "finger is a policy choice."
    )
