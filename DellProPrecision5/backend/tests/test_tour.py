"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Pro Precision 5's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import SOLDERED_LEDGER, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY,
        simulate(),
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
        photo_regions=app.tour.PHOTO_REGIONS,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_is_the_removal_step():
    """The narration and the trace make the same claim at the same moment:
    the module is out, one part has left, no mainboard has — and one step
    earlier nothing had left at all."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "remove"
    assert state.label == "The 16 GB module comes out — the mainboard stays"
    assert state.installed_memory_gb == 0
    assert (state.parts_retired, state.mainboards_replaced) == (1, 0)
    assert (state.cf_parts_retired, state.cf_mainboards_replaced) == (6, 1)
    assert trace[i - 1].parts_retired == 0 and trace[i - 1].cf_mainboards_replaced == 0


def test_the_signature_step_lights_the_module_and_everything_that_stays():
    """It lights the module and every soldered part, and nothing else: the
    picture is the ledger. The numbers it quotes are the ledger's."""
    step = STEPS[SIGNATURE_STEP_ID]
    soldered = {r.id for r in ANATOMY.regions if r.attach == "soldered"}
    assert set(step.region_ids) == soldered | {"lpcamm2"}
    assert len(soldered) + 1 == len(SOLDERED_LEDGER.parts_retired) == 6
    assert "six parts" in step.script and "zero mainboards" in step.script
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["the-long-first-boot"]
    assert step.trace_cursor == longest and trace[longest].phase == "train"
    assert "illustrative" in step.script


def test_the_geometry_beat_frames_the_processor_and_the_module_only():
    step = STEPS["why-it-sits-beside-the-processor"]
    assert set(step.region_ids) == {"soc", "connector", "lpcamm2"}
    assert simulate()[step.trace_cursor].phase == "open"


def test_the_fit_beat_names_the_speed_gap():
    step = STEPS["pressed-not-plugged"]
    assert simulate()[step.trace_cursor].phase == "fit"
    assert "8533" in step.script and "9600" in step.script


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


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "a-laptop-from-below"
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


def test_upgrade_endpoint_serves_the_trace_and_both_ledgers():
    client = TestClient(api)
    body = client.get("/api/upgrade?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert all(s["mainboardsReplaced"] == 0 for s in body["trace"])
    assert body["ledger"]["partsRetired"] == ["lpcamm2"]
    assert body["ledger"]["mainboardsReplaced"] == 0
    assert body["solderedLedger"]["mainboardsReplaced"] == 1
    assert len(body["solderedLedger"]["partsRetired"]) == 6


def test_a_step_shows_a_photo_only_of_something_it_lights():
    """A photo appears on a beat that lights the part it shows, never on the
    opening beat, and every photo the tour carries is shown somewhere."""
    from app.tour import PHOTO_REGIONS

    known = set(TOUR_RESPONSE.layers)  # the layer map covers the whole map
    photos = {p.id for p in TOUR_RESPONSE.tour.photos}
    assert photos and set(PHOTO_REGIONS) == photos
    for pid, regions in PHOTO_REGIONS.items():
        assert regions and set(regions) <= known, pid
    steps = TOUR_RESPONSE.tour.steps
    assert steps[0].photo_id is None, "never on the first beat"
    shown = set()
    for step in steps:
        if step.photo_id is None:
            continue
        shown.add(step.photo_id)
        assert set(PHOTO_REGIONS[step.photo_id]) & set(step.region_ids), (
            f"{step.id} shows {step.photo_id!r} but lights none of "
            f"{PHOTO_REGIONS[step.photo_id]}"
        )
    assert shown == photos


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
    """The correct choice, the explanation and the trace step the signature
    beat pins all carry the same claim, in the same words."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "one module" in right.text
    assert "single slot" in q.explanation
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "one module, zero mainboards" in state.description
    for wrong in (c for c in q.choices if not c.correct):
        assert "one module" not in wrong.text
