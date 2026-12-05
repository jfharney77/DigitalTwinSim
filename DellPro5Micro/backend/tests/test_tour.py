"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Pro 5 Micro's."""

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
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0
    assert (steps[-1].camera.w, steps[-1].camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_pins_the_peak_of_the_ledger():
    """Narration and trace agree at the same moment: the ports are loaded,
    the draw is the day's highest, and nothing is over budget."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].label == "Ports loaded — 85 of 90 watts, nothing over"
    assert trace[i].system_watts == max(s.system_watts for s in trace) == 85
    assert trace[i].adapter_rating_watts == 90
    assert trace[i].headroom_watts == 5
    assert trace[i].over_budget_watts == 0
    assert trace[i].internal_power_supplies == 0
    script = STEPS[SIGNATURE_STEP_ID].script
    assert "85 W" in script and "90 W" in script and "zero" in script


def test_the_signature_step_shows_the_whole_power_path():
    """The camera holds the adapter, the jack, the processor and the USB
    devices in one frame, and all four are lit."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("adapter", "dc-in", "soc", "usb-ports", "usb-devices"):
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
        assert rid in step.region_ids
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["one-blower-sets-the-pace"]
    assert longest == step.trace_cursor
    assert "cooling" in step.region_ids
    assert "StorageReview" in step.script


def test_beats_light_only_what_the_trace_lights():
    """A beat may light fewer regions than its trace step, never others."""
    trace = simulate()
    for step in TOUR.steps:
        lit = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= lit, (step.id, set(step.region_ids) - lit)


def test_the_usb_devices_are_lit_on_exactly_one_beat():
    assert [s.id for s in TOUR.steps if "usb-devices" in s.region_ids] == [SIGNATURE_STEP_ID]


def test_the_adapter_is_lit_on_every_beat_that_lights_anything_outside():
    outside = {r.id for r in ANATOMY.regions if r.zone == "outside"}
    for step in TOUR.steps:
        if outside & set(step.region_ids):
            assert "adapter" in step.region_ids, step.id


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
    assert base["tour"]["steps"][0]["id"] == "a-litre-of-laptop-parts"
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


def test_stand_ins_are_labelled_where_the_tour_quotes_them():
    """At the standard level, the beats that quote component watts say they
    are illustrative."""
    for sid in ("power-arrives-converted", "laptop-parts-inside",
                "all-cores-at-once", SIGNATURE_STEP_ID):
        assert "illustrative" in STEPS[sid].script, sid


def test_workday_endpoint_serves_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/workday?level=1").json()
    peak = body["trace"][6]
    for key in ("overBudgetWatts", "internalPowerSupplies", "adapterRatingWatts",
                "systemWatts", "headroomWatts", "packageWatts", "memoryWatts",
                "storageWatts", "platformWatts", "portsWatts", "wallWatts",
                "adapterLossWatts", "chassisHeatWatts", "fanPercent",
                "performancePercent", "adapterConnected", "cycleCost"):
        assert key in peak, key
    assert peak["systemWatts"] == 85 and peak["overBudgetWatts"] == 0
    assert body["adapterRatingWatts"] == 90.0
    assert all(s["overBudgetWatts"] == 0 for s in body["trace"])
    assert all(s["internalPowerSupplies"] == 0 for s in body["trace"])
    assert client.get("/api/health").status_code == 200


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


def test_the_correct_choice_is_the_ledger_the_peak_step_computes():
    """The port load joins the adapter's ledger and the package is not cut:
    the pinned step's numbers rule out both wrong choices."""
    q = _asking().question
    correct = next(c for c in q.choices if c.correct)
    assert "85 W" in correct.text and "same adapter" in correct.text
    trace = simulate()
    cursor = STEPS[SIGNATURE_STEP_ID].trace_cursor
    step, before = trace[cursor], trace[STEPS[_asking().id].trace_cursor]
    assert step.ports_watts == 15 and step.system_watts == 85
    assert step.adapter_rating_watts == 90 and step.over_budget_watts == 0
    assert step.package_watts == before.package_watts == 52
    assert before.system_watts == 70
