"""The narrated tour (ACTIVE_TWIN_SPEC.md section 6), checked against this
twin's own map and trace. The shared rules live in
``twinkit.testing.assert_tour_invariants``; what stays here is this twin's own."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import CLOUD_DISKS, CLOUD_VMS, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
BOXES = {r.id: r for r in ANATOMY.regions}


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


def test_six_to_nine_beats_exterior_first():
    """The storyboard shape: 6-9 beats, beat one shows the whole map at layer
    0, beat two peels the first layer, the last closes it back up."""
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_shows_one_file_system_on_two_kinds_of_machine():
    """The hardware-deleted beat lights both namespaces with every appliance
    node and every virtual machine and their storage, and frames all of it —
    the mirrored comparison is the claim."""
    step = STEPS[SIGNATURE_STEP_ID]
    lit = set(step.region_ids)
    assert {"ns-onprem", "ns-azure"} <= lit
    assert set(CLOUD_VMS) <= lit and set(CLOUD_DISKS) <= lit
    assert {r.id for r in ANATOMY.regions if r.kind in ("node", "media")} <= lit
    assert not any(BOXES[r].kind in ("client", "protocol") for r in lit)


def test_the_signature_step_pins_the_form_trace_step():
    """The narration and the trace say the same thing at the same moment:
    OneFS forms a cluster on virtual machines, and the namespace count is 1."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "form"
    assert state.label == "OneFS boots on the virtual machines and forms one cluster"
    assert state.namespaces == 1 and trace[i - 1].namespaces == 0
    assert state.dell_hardware_in_azure == 0
    assert "ns-azure" in state.active_regions


def test_the_longest_stage_gets_a_beat_on_the_link():
    """The first full sync is the trace's longest stage; the tour stops on
    it and lights the link that bounds it."""
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    beats = [s for s in TOUR.steps if s.trace_cursor == longest]
    assert beats and beats[0].id == "bounded-by-the-link"
    assert "link" in beats[0].region_ids
    assert trace[longest].link_gbps > 0


def test_the_attach_beat_pins_the_unchanged_application():
    state = simulate()[STEPS["gpus-mount-the-path"].trace_cursor]
    assert state.phase == "attach"
    assert state.application_changes == 0 and state.format_conversions == 0
    assert "gpu-azure" in STEPS["gpus-mount-the-path"].region_ids
    assert "link" not in STEPS["gpus-mount-the-path"].region_ids


def test_a_beat_never_lights_a_cloud_region_the_trace_has_not_created():
    """Narration must not run ahead of the trace: any Azure-side region a
    beat lights is active at the trace step the beat pins."""
    trace = simulate()
    azure = {r.id for r in ANATOMY.regions if r.x >= 58} | {"synciq", "link"}
    for step in TOUR.steps:
        active = set(trace[step.trace_cursor].active_regions)
        for rid in step.region_ids:
            if rid in azure:
                assert rid in active, (step.id, rid)


def test_the_costs_are_narrated():
    reg = registry()
    text = " ".join(reg[s.script][3] for s in TOUR.steps)
    assert "30 hours" in text
    assert "not a backup" in text
    assert "18 nodes" in text and "252" in text
    assert "not published" in text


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
    assert base["tour"]["steps"][0]["id"] == "two-estates"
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


def test_every_beat_frames_every_region_it_lights():
    """A lit region the camera cuts off is narration pointing at nothing:
    every beat's camera must contain every region it lights."""
    for step in TOUR.steps:
        cam = step.camera
        for rid in step.region_ids:
            r = BOXES[rid]
            assert cam.x - 1e-6 <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, (step.id, rid)
            assert cam.y - 1e-6 <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, (step.id, rid)


def test_scripts_carry_no_internal_labels():
    """Narration is read by people: no 'Signature:' style scaffolding and no
    step numbering, at any level."""
    import re

    reg = registry()
    for step in TOUR.steps:
        for text in reg[step.script].values():
            assert "Signature" not in text, step.id
            assert not re.match(r"\s*(step\s*)?\d+[.:)]", text, re.I), step.id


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


def test_the_answer_is_the_cost_the_signature_step_states():
    """The correct choice says about half under +2n; the pinned step says so."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "About half" in right.text and "+2n" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "+2n" in state.description and "roughly half" in state.description
    assert "about half of raw capacity at four nodes" in q.explanation
