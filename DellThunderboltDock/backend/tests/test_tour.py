"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the dock's."""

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


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    for s in (steps[0], steps[-1]):
        assert s.layer_reveal == 0
        assert (s.camera.w, s.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert max(s.layer_reveal for s in steps) == max(layer_map(ANATOMY).values())


def test_the_signature_step_pins_dells_rung():
    """Narration and trace agree at the same moment: the contract has just
    gone from the standard's 240 W to Dell's 300 W, on the same one cable."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "contract"
    assert trace[i].label == "Dell's step beyond the standard — up to 300 W"
    assert trace[i].contract_watts == 300.0 and trace[i - 1].contract_watts == 240.0
    assert trace[i].pd_mode == "dell-extended" and trace[i - 1].pd_mode == "epr"
    assert trace[i].cables_to_host == trace[i - 1].cables_to_host == 1


def test_the_signature_step_frames_the_power_path_end_to_end():
    """Laptop, cable, PD controller, power stage and adapter are all in frame
    and all lit, with nothing peeled away."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    path = ["host", "host-cable", "pd-controller", "power-stage", "adapter"]
    for rid in path:
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(path) == set(step.region_ids)
    assert step.layer_reveal == 0


def test_the_ladder_beat_comes_just_before_the_signature():
    ids = list(STEPS)
    assert ids.index("the-ladder-to-240") == ids.index(SIGNATURE_STEP_ID) - 1
    trace = simulate()
    ladder = trace[STEPS["the-ladder-to-240"].trace_cursor]
    assert ladder.pd_mode == "epr" and ladder.contract_watts == 240.0


def test_power_beats_come_before_data_beats():
    """The tour tells it in the order the twin argues it: no beat pinned to a
    step with a trained link precedes the signature beat."""
    trace = simulate()
    sig = list(STEPS).index(SIGNATURE_STEP_ID)
    for step in TOUR.steps[: sig + 1]:
        assert trace[step.trace_cursor].link_down_gbps == 0, step.id
    for step in TOUR.steps[sig + 1:]:
        assert trace[step.trace_cursor].link_down_gbps > 0, step.id


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["displays-are-the-bandwidth"].trace_cursor


def test_the_boost_beat_is_pinned_to_the_boost_step():
    trace = simulate()
    s = trace[STEPS["one-lane-turns-around"].trace_cursor]
    assert s.bandwidth_boost and not trace[s.step - 1].bandwidth_boost


def test_display_outputs_are_lit_only_on_steps_where_they_are_lit_in_the_trace():
    trace = simulate()
    displays = {r.id for r in ANATOMY.regions if r.kind == "display"}
    for step in TOUR.steps:
        lit = displays & set(step.region_ids)
        assert lit <= set(trace[step.trace_cursor].active_regions), step.id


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
    assert base["tour"]["steps"][0]["id"] == "a-desk-behind-one-cable"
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


def test_the_300_watt_claim_is_always_dells():
    """Any beat, at any level, that quotes 300 W says whose figure it is."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if "300 W" in s["script"] or "300 watts" in s["script"]:
                assert "Dell" in s["script"], (level, s["id"])


def test_dock_endpoint_serves_the_hero_counter_and_both_ledgers():
    client = TestClient(api)
    body = client.get("/api/dock?level=1").json()
    state = body["trace"][5]
    for key in ("cablesToHost", "pdMode", "contractVolts", "contractAmps",
                "contractWatts", "adapterWatts", "hostWatts", "downstreamWatts",
                "dockWatts", "linkDownGbps", "linkUpGbps", "bandwidthBoost",
                "displayGbps", "usbGbps", "pcieGbps", "ethernetGbps",
                "tunnelledGbps", "upstreamGbps", "displaysLit", "ethernetMbps",
                "elapsedMs", "cycleCost", "activeRegions"):
        assert key in state, key
    assert state["contractVolts"] is None and state["contractWatts"] == 300.0
    assert body["adapterRatingWatts"] == 330.0
    assert body["downstreamBudgetWatts"] == 70.5
    assert [c["host"] for c in body["contracts"]] == [
        "dell-300", "epr-48v", "epr-36v", "epr-28v", "spr-20v",
    ]
    assert body["contracts"][1]["shortfallWatts"] == 40.0
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/dock?level=9").status_code == 422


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
    """The correct choice raises the contract to 300 W for a Dell laptop; the
    trace goes from 240 to 300 W at the step the signature beat pins."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "300 W" in right.text and "unpublished" in right.text
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].contract_watts == 300.0 and trace[i].pd_mode == "dell-extended"
    assert trace[_asking().trace_cursor].contract_watts == 240.0
    assert "6.25 A against a 5 A cable limit" in q.explanation
    assert "6.25 A against a 5 A cable limit" in STEPS[SIGNATURE_STEP_ID].script
