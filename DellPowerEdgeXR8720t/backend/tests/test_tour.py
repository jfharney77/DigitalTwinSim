"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the XR8720t's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import SITE, SLED, servers_needed, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
KIND = {r.id: r.kind for r in ANATOMY.regions}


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


def test_the_signature_id_is_the_assigned_one():
    assert SIGNATURE_STEP_ID == "one-sled-one-cell-site"


def test_six_to_nine_beats_exterior_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_site_on_air_on_one_sled():
    """The narration and the trace say the same thing at the same moment:
    sectors are on air here and were not one step before, and the three
    counters read 0 cards, 1 server (recomputed here), 0 unsynced."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "onair"
    assert state.label == "Sectors on air"
    assert state.sectors_on_air == SITE["sectors"] and trace[i - 1].sectors_on_air == 0
    assert state.servers_per_site == servers_needed(SITE, SLED) == 1
    assert state.accelerator_cards == 0
    assert state.unsynced_sectors == 0 and state.timing_locked


def test_the_signature_step_lights_the_whole_sled_and_frames_it():
    step = STEPS[SIGNATURE_STEP_ID]
    trace = simulate()
    assert set(step.region_ids) == {r.id for r in ANATOMY.regions}
    assert set(step.region_ids) == set(trace[step.trace_cursor].active_regions)
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_clock_beat_pins_the_lock_and_comes_before_any_port_beat():
    """The beat about timing sits on the step where the lock is reached,
    with no sector on air, and no earlier beat lights a fronthaul card."""
    trace = simulate()
    beat = STEPS["clock-before-carrier"]
    state = trace[beat.trace_cursor]
    assert state.phase == "timing" and state.timing_locked
    assert not trace[beat.trace_cursor - 1].timing_locked
    assert state.sectors_on_air == 0
    assert {"timing", "ports-embedded"} == set(beat.region_ids)
    order = list(STEPS)
    for sid in order[: order.index("clock-before-carrier") + 1]:
        assert not {KIND[r] for r in STEPS[sid].region_ids} & {"nic"}, sid
    assert order.index("clock-before-carrier") < order.index(SIGNATURE_STEP_ID)


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["clock-before-carrier"].trace_cursor


def test_the_fronthaul_beat_matches_the_trace():
    trace = simulate()
    beat = STEPS["every-radio-on-one-face"]
    state = trace[beat.trace_cursor]
    assert state.phase == "fronthaul" and state.fronthaul_links_up == 18
    assert set(beat.region_ids) <= set(state.active_regions)
    assert {KIND[r] for r in beat.region_ids} == {"nic", "ports"}


def test_the_accelerator_beat_is_the_deepest_layer_and_the_layer_one_step():
    trace = simulate()
    beat = STEPS["the-accelerator-is-inside"]
    state = trace[beat.trace_cursor]
    assert state.phase == "layer1" and state.phy_running
    assert not trace[beat.trace_cursor - 1].phy_running
    assert set(beat.region_ids) == {"cores", "vran-boost"}
    layers = layer_map(ANATOMY)
    assert beat.layer_reveal == max(layers.values()) == layers["vran-boost"]
    assert [rid for rid, n in layers.items() if n == beat.layer_reveal] == ["vran-boost"]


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
    assert base["tour"]["steps"][0]["id"] == "a-sled-at-the-foot-of-a-mast"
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
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_illustrative_figures_are_labelled():
    """Whenever the narration quotes a duration, a wattage or the sector
    count, it says the figure is illustrative (or, at level 1, an example),
    at every authored level."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if any(tok in text for tok in ("minute", " W ", "~90 s", "~300 s", "t+720", "sectors")):
                assert "illustrative" in text or "an example" in text, (level, s["id"])


def test_the_single_server_claim_is_always_dells():
    """The first beat states the claim and attributes it."""
    client = TestClient(api)
    for level in (1, 3):
        first = client.get(f"/api/tour?level={level}").json()["tour"]["steps"][0]
        script = " ".join(first["script"].split())
        assert "Dell's own claim" in script or "by its own analysis" in script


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


def test_the_correct_choice_is_the_count_the_engine_computes():
    """One sled, and only with the 72-core part: the pinned step's counter
    and its description both say so."""
    q = _asking().question
    correct = next(c for c in q.choices if c.correct)
    assert correct.text.startswith("One sled") and "72-core" in correct.text
    step = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert step.servers_per_site == 1
    assert "72-core" in step.description and "40-core" in step.description
    assert "40-core" in q.explanation
