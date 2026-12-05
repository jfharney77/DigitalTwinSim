"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the XE9685L's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import liquid_cooled_ids, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
GPUS = {r.id for r in ANATOMY.regions if r.kind == "gpu"}
NICS = {r.id for r in ANATOMY.regions if r.id.startswith("nic-")}
FANS = {r.id for r in ANATOMY.regions if r.kind == "airflow"}
COOLANT = {r.id for r in ANATOMY.regions if r.kind == "coolant"}
LIQUID = set(liquid_cooled_ids(ANATOMY))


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


def test_six_to_nine_beats_exterior_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[1].layer_reveal >= 1
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_heat_split():
    """The narration and the trace say the same thing at the same moment:
    full load, liquid plus air equal to the draw, liquid at Dell's 70%."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "load"
    assert state.label == "Full load: 70% of the heat in liquid, 30% still in air"
    assert state.liquid_watts + state.air_watts == state.power_watts
    assert abs(state.liquid_share_percent - 70) < 1
    assert state.air_watts > 0
    script = STEPS[SIGNATURE_STEP_ID].script
    for figure in (state.power_watts, state.liquid_watts, state.air_watts):
        assert f"{figure:,} W" in script, figure
    assert f"{state.liquid_share_percent}%" in script


def test_the_signature_step_lights_exactly_the_liquid_side():
    """Lit: everything the engine's geometry finds inside the loop, plus the
    two coolant bands, all on camera, with the cold plates peeled."""
    step = STEPS[SIGNATURE_STEP_ID]
    assert set(step.region_ids) == LIQUID | COOLANT
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_air_beat_follows_and_lights_nothing_liquid():
    """The 30% gets its own beat straight after the signature, on the same
    trace step, lighting only regions outside the loop and including every
    fan."""
    ids = list(STEPS)
    air = STEPS["the-air-that-remains"]
    assert ids.index(air.id) == ids.index(SIGNATURE_STEP_ID) + 1
    assert air.trace_cursor == STEPS[SIGNATURE_STEP_ID].trace_cursor
    lit = set(air.region_ids)
    assert not lit & (LIQUID | COOLANT)
    assert FANS <= lit
    load = simulate()[air.trace_cursor]
    assert lit <= set(load.active_regions)


def test_liquid_beat_comes_before_any_powered_beat():
    trace = simulate()
    liquid = STEPS["liquid-before-silicon"]
    assert trace[liquid.trace_cursor].phase == "coolant"
    assert trace[liquid.trace_cursor].power_watts == 0
    assert liquid.trace_cursor < STEPS["fans-in-a-liquid-server"].trace_cursor


def test_the_fan_beat_is_the_first_step_with_fans():
    trace = simulate()
    beat = STEPS["fans-in-a-liquid-server"]
    assert FANS <= set(beat.region_ids)
    assert trace[beat.trace_cursor].fan_percent > 0
    assert trace[beat.trace_cursor - 1].fan_percent == 0


def test_the_nic_beat_follows_the_fuse_and_the_share_falls_there():
    trace = simulate()
    nic_step = STEPS["nics-are-air-cooled"]
    fuse_step = STEPS["nvlink-stops-at-eight"]
    assert nic_step.trace_cursor > fuse_step.trace_cursor
    assert trace[fuse_step.trace_cursor].gpus_in_domain == 8
    assert trace[nic_step.trace_cursor].phase == "fabric"
    assert trace[nic_step.trace_cursor].nics_up == 8
    assert NICS <= set(nic_step.region_ids)
    assert (
        trace[nic_step.trace_cursor].liquid_share_percent
        < trace[fuse_step.trace_cursor].liquid_share_percent
    )


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["eight-gpus-wake"].trace_cursor


def test_gpus_are_lit_as_a_set():
    for step in TOUR.steps:
        lit = GPUS & set(step.region_ids)
        assert not lit or lit == GPUS, step.id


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
    assert base["tour"]["steps"][0]["id"] == "four-u-from-above"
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


def test_rack_figures_in_the_narration_match_the_engine():
    """The closing beat quotes the rack; the numbers are the engine's."""
    from app.engine import rack_arithmetic

    rack = rack_arithmetic(simulate()[-1])
    script = STEPS["twelve-in-a-rack"].script
    assert str(rack.gpus_per_rack) in script
    assert f"{rack.rack_units_of_servers} rack units" in script
    assert f"{round(rack.rack_liquid_watts / 1000)} kW" in script
    assert f"{round(rack.rack_air_watts / 1000)} kW" in script
    assert f"{rack.air_cooled_gpus_in_same_units} GPUs" in script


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
        assert q["prompt"].strip() and q["explanation"].strip()
        seen[level] = q
    assert seen[3]["prompt"] == _asking().question.prompt
    assert seen[1] != seen[3] != seen[5]


def test_the_answer_is_the_share_the_full_load_step_reaches():
    """The correct choice says the share rises to about 70%, and the trace
    agrees: the liquid share is higher at the signature cursor than on the
    asking beat, and the pinned description gives 70.1%."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "rises to about 70%" in right.text
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "70.1%" in state.description and "70.1%" in q.explanation
    for watts in ("9,100 W", "3,880 W", "12,980 W"):
        assert watts in state.description and watts in q.explanation
    assert state.label.startswith("Full load")
