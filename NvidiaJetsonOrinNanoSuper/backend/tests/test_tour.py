"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Jetson Orin Nano Super's."""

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


def test_the_signature_step_pins_the_25_w_run_on_the_same_parts():
    """Narration and trace agree at the same moment: the 25 W row is in
    force, the model runs faster, and both ledgers read zero."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].label == (
        "25 W mode — the same model on the same parts, 1.4 times the rate"
    )
    assert trace[i].phase == "high" and trace[i].power_mode == "25W"
    assert trace[i].hardware_changed == 0
    assert trace[i].watts_over_mode_budget == 0
    assert trace[i].settings_changed == 4
    assert trace[i].module_watts == 24 and trace[i].mode_budget_watts == 25
    assert trace[i].tokens_per_second > trace[3].tokens_per_second == 27.7
    script = STEPS[SIGNATURE_STEP_ID].script
    for phrase in ("24 W of 25", "zero", "27.7", "43.1", "interpolation"):
        assert phrase in script, phrase


def test_the_signature_step_shows_both_sides_of_the_map():
    """The camera holds the lit row and the silicon in one frame, the row
    lit is the 25 W one, and the beat is the tour's longest."""
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("mode-25w", "cpu", "gpu", "memory"):
        r = BOXES[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
        assert rid in step.region_ids
    assert "mode-15w" not in step.region_ids
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert step.duration_ms == max(s.duration_ms for s in TOUR.steps)


def test_the_same_hardware_is_narrated_at_both_budgets():
    """The 15 W beat and the signature beat light the same hardware."""
    hardware = {r.id for r in ANATOMY.regions if r.zone != "software"}
    low = set(STEPS["fifteen-watts-spent"].region_ids) & hardware
    high = set(STEPS[SIGNATURE_STEP_ID].region_ids) & hardware
    assert low == high == {"cpu", "gpu", "memory", "cooling"}


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["heat-is-the-price"]
    assert longest == step.trace_cursor
    assert "cooling" in step.region_ids
    assert "99 C" in step.script and "tokens per joule" in step.script


def test_the_switch_and_the_memory_each_get_a_beat():
    trace = simulate()
    switch = STEPS["one-command-no-screwdriver"]
    assert trace[switch.trace_cursor].phase == "switch"
    assert set(switch.region_ids) == {"nvpmodel", "mode-25w"}
    assert "nvpmodel -m 1" in switch.script
    memory = STEPS["eight-gigabytes-shared"]
    assert trace[memory.trace_cursor].phase == "load"
    assert "memory" in memory.region_ids and "8 GB" in memory.script


def test_beats_light_only_what_the_trace_lights():
    """A beat may light fewer regions than its trace step, never others."""
    trace = simulate()
    for step in TOUR.steps:
        lit = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= lit, (step.id, set(step.region_ids) - lit)


def test_the_uncapped_row_is_never_lit():
    assert all("mode-maxn" not in s.region_ids for s in TOUR.steps)


def test_lit_regions_are_never_deeper_than_the_layer_revealed():
    layers = layer_map(ANATOMY)
    for step in TOUR.steps[:-1]:
        for rid in step.region_ids:
            assert layers[rid] <= step.layer_reveal, (step.id, rid)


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
    assert base["tour"]["steps"][0]["id"] == "a-kit-and-a-table"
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
    """At the standard level, the beats that quote watts, sizes or
    temperatures say they are illustrative."""
    for sid in ("boots-into-a-row", "eight-gigabytes-shared",
                "fifteen-watts-spent", SIGNATURE_STEP_ID, "heat-is-the-price"):
        assert "illustrative" in STEPS[sid].script, sid


def test_powermode_endpoint_serves_the_hero_counters():
    client = TestClient(api)
    body = client.get("/api/powermode?level=1").json()
    high = body["trace"][5]
    for key in ("hardwareChanged", "wattsOverModeBudget", "settingsChanged",
                "partsCount", "powerMode", "nvpmodelId", "modeBudgetWatts",
                "cpuCoresOnline", "cpuMaxMhz", "gpuMaxMhz", "memoryMaxMhz",
                "cpuWatts", "gpuWatts", "memoryWatts", "socWatts",
                "moduleWatts", "headroomWatts", "carrierWatts", "kitWatts",
                "tokensPerSecond", "tokensPerJoule", "memoryTotalGb",
                "memoryUsedGb", "memoryFreeGb", "junctionTempC", "throttled",
                "fanPercent", "elapsedMinutes", "powered", "cycleCost"):
        assert key in high, key
    assert high["moduleWatts"] == 24 and high["modeBudgetWatts"] == 25
    assert body["memoryTotalGb"] == 8.0 and body["throttleTripC"] == 99.0
    assert [m["name"] for m in body["modes"] if m["config"] == "super"] == [
        "15W", "25W", "MAXN_SUPER",
    ]
    assert body["modes"][4]["budgetWatts"] is None
    assert all(s["hardwareChanged"] == 0 for s in body["trace"])
    assert all(s["wattsOverModeBudget"] == 0 for s in body["trace"])
    assert client.get("/api/health").status_code == 200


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


def test_the_answer_is_the_rate_the_trace_gives_at_25_w():
    """The correct choice says about 39 and 1.4 times; the pinned step's label
    and description say the same."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "39 tokens per second" in right.text and "1.4 times" in right.text
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "1.4 times the rate" in state.label
    assert "about 39 tokens per second, 1.4 times the 15 W rate" in state.description
    assert "about 39 tokens per second, 1.4 times the 15 W rate" in q.explanation
