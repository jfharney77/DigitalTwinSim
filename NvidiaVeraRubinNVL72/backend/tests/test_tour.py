"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the compute tray's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.models import BACKBONE_KINDS, CHASSIS_KINDS, OUTSIDE_KINDS
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
IN_TRAY = {r.id for r in ANATOMY.regions if r.in_tray}
OUTSIDE = {r.id for r in ANATOMY.regions if r.kind in OUTSIDE_KINDS}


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


def test_six_to_nine_beats_outside_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_layers_peel_from_the_rack_to_the_midplane():
    layers = layer_map(ANATOMY)
    for r in ANATOMY.regions:
        if r.kind in OUTSIDE_KINDS:
            assert layers[r.id] == 0
        elif r.kind in BACKBONE_KINDS | CHASSIS_KINDS:
            assert layers[r.id] == 2
        else:
            assert layers[r.id] == 1


def test_the_signature_step_pins_the_counted_zero():
    """The narration and the trace make the same claim at the same moment
    (compared by label): the tray is running and no cable is inside it."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert SIGNATURE_STEP_ID == "tray-without-cables"
    assert state.phase == "run"
    assert state.label == "Running: no cable inside the tray"
    assert state.internal_cables_in_tray == 0 and state.internal_mates == 10
    assert state.cf_internal_cables == 10 and state.cf_internal_hoses == 10
    assert state.tray_serving


def test_the_signature_step_lights_the_inside_of_the_tray_and_nothing_else():
    """Everything inside the tray is lit, nothing outside it is, and the
    camera shows the whole map with every layer revealed."""
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) == IN_TRAY
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["proven-by-test"].trace_cursor


def test_the_cables_that_exist_get_a_beat():
    """The tour shows the faceplate cables and the cabled spine: the zero
    is never narrated as a claim about the rack."""
    trace = simulate()
    step = STEPS["cables-on-the-outside"]
    assert trace[step.trace_cursor].faceplate_cables == 9
    assert "fabric" in step.region_ids
    assert "5,000" in STEPS["meets-the-rack"].script
    assert "rack-spine" in STEPS["meets-the-rack"].region_ids


def test_assembly_beats_come_before_service_beats():
    trace = simulate()
    phases = [trace[s.trace_cursor].phase for s in TOUR.steps]
    assert phases.index("run") < phases.index("service") < phases.index("returned")
    assert trace[STEPS["one-module-out"].trace_cursor].internal_mates == 8
    assert "bay-left" in STEPS["one-module-out"].region_ids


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
    assert base["tour"]["steps"][0]["id"] == "one-tray-of-eighteen"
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


def test_the_assemble_endpoint_serves_the_trace():
    client = TestClient(api)
    body = client.get("/api/assemble").json()
    assert len(body["trace"]) == len(simulate())
    assert all(s["internalCablesInTray"] == 0 for s in body["trace"])
    assert body["arithmetic"]["cfCables"] == 10
    assert body["introTitle"] and body["intro"]
    assert client.get("/api/assemble?level=1").json()["intro"] != body["intro"]
    assert client.get("/api/health").status_code == 200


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


def test_the_time_claims_are_always_nvidias():
    """Wherever the narration gives five minutes or two hours, it says
    whose figure it is."""
    client = TestClient(api)
    for level in (1, 3, 5):
        for s in client.get(f"/api/tour?level={level}").json()["tour"]["steps"]:
            text = s["script"]
            if "five minutes" in text or "two hours" in text or "6,000" in text:
                assert "NVIDIA" in text, (level, s["id"])


def test_a_step_shows_a_photo_only_of_a_region_it_lights():
    """future_enhancements/03: a photo appears only on a beat that lights a
    region it illustrates, never on the first beat, and every photo the tour
    carries is local, used and mapped to real regions."""
    import pathlib

    from app.anatomy import ANATOMY
    from app.tour import PHOTO_REGIONS, TOUR_RESPONSE

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    tour = TOUR_RESPONSE.tour
    photos = {p.id: p for p in tour.photos}
    assert photos and set(photos) == set(PHOTO_REGIONS)
    region_ids = {r.id for r in ANATOMY.regions}
    for pid, regions in PHOTO_REGIONS.items():
        assert regions and set(regions) <= region_ids, pid
        assert photos[pid].url.startswith("/photos/"), pid
        assert (public / photos[pid].url.lstrip("/")).is_file(), pid
        assert photos[pid].caption.strip() and photos[pid].credit.strip(), pid
    assert tour.steps[0].photo_id is None, "never on the first beat"
    shown = set()
    for step in tour.steps:
        if step.photo_id is None:
            continue
        shown.add(step.photo_id)
        lit = set(PHOTO_REGIONS[step.photo_id]) & set(step.region_ids)
        assert lit, f"{step.id} shows {step.photo_id} and lights none of its regions"
    assert shown == set(photos), "a photo no step shows"


def test_region_photos_are_the_tours_photos():
    """The anatomy page and the tour show the same file, caption and credit,
    and a region carries a photograph only if the photograph illustrates it."""
    from app.anatomy import ANATOMY
    from app.tour import PHOTO_REGIONS, TOUR_RESPONSE

    by_url = {p.url: p for p in TOUR_RESPONSE.tour.photos}
    attached = [r for r in ANATOMY.regions if r.photo is not None]
    assert attached
    for r in attached:
        photo = by_url[r.photo.url]
        assert (r.photo.caption, r.photo.credit) == (photo.caption, photo.credit), r.id
        assert r.id in PHOTO_REGIONS[photo.id], r.id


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


def test_the_correct_choice_is_the_cabled_sum_the_trace_reports():
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "10 cables" in right.text and "10 hoses" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "returns 10 cables and 10 hoses for the same modules" in state.description
    assert "10 cables and 10 hoses" in q.explanation
