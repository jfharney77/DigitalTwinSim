"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the GeForce RTX 5090's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import FITTED_SENSE, SENSE_STATES, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
SENSE = SENSE_STATES[FITTED_SENSE]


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


def test_the_signature_id_is_the_one_the_course_links():
    assert SIGNATURE_STEP_ID == "sense-pins-set-the-limit"


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_is_the_sense_step():
    """The narration and the trace make the same claim at the same moment:
    the sense pins are read, the limit is set, and the connector has not yet
    carried anything."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "sense"
    assert state.label == "The sense pins are read — the limit exists before the load"
    assert state.sense_pins_read and not trace[i - 1].sense_pins_read
    assert state.sensed_limit_watts == SENSE.sustained_w
    assert state.active_limit_watts == SENSE.initial_w
    assert state.connector_watts == 0
    assert all(s.connector_watts == 0 for s in trace[: i + 1])
    assert state.watts_drawn_above_sensed_limit == 0


def test_the_signature_script_quotes_the_engines_numbers():
    """Every limit the signature beat speaks is one the engine holds."""
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == SIGNATURE_STEP_ID]
        assert str(SENSE.sustained_w) in script, level
        assert str(SENSE.initial_w) in script, level
    standard = STEPS[SIGNATURE_STEP_ID].script
    for s in SENSE_STATES.values():
        if 0 < s.sustained_w < SENSE.sustained_w:
            assert str(s.sustained_w) in standard, s.id


def test_the_signature_step_frames_the_sense_pins_and_the_logic_that_reads_them():
    step = STEPS[SIGNATURE_STEP_ID]
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    lit = {kinds[r] for r in step.region_ids}
    assert {"sense", "controller", "cable"} <= lit
    assert "powerpin" not in lit and "merge" not in lit, "no load yet"
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in step.region_ids:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid


def test_the_longest_stage_gets_a_beat_and_it_is_the_honest_one():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["six-pins-one-measurement"]
    assert longest == step.trace_cursor
    assert trace[longest].phase == "sustained"
    assert "input-plane" in step.region_ids
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == step.id]
        assert "9.2" in script, level


def test_the_cable_beat_comes_before_any_power():
    trace = simulate()
    step = STEPS["one-plug-sixteen-pins"]
    assert trace[step.trace_cursor].phase == "cabled"
    assert trace[step.trace_cursor].card_watts == 0
    assert {"cable", "sense0", "sense1"} <= set(step.region_ids)


def test_the_load_beats_are_the_ramp_and_full_power():
    trace = simulate()
    assert trace[STEPS["the-connector-takes-the-load"].trace_cursor].phase == "ramp"
    full = trace[STEPS["full-power-under-the-limit"].trace_cursor]
    assert full.phase == "full"
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        (script,) = [
            s["script"] for s in body["tour"]["steps"]
            if s["id"] == "full-power-under-the-limit"
        ]
        assert str(full.connector_watts) in script, level
        assert str(full.headroom_watts) in script, level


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
    assert base["tour"]["steps"][0]["id"] == "a-card-drawn-by-its-power"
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


def test_power_endpoint_serves_the_trace_and_both_tables():
    client = TestClient(api)
    body = client.get("/api/power?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert all(s["wattsDrawnAboveSensedLimit"] == 0 for s in body["trace"])
    assert {"slotWatts", "connectorWatts", "cardWatts", "sensePinsRead",
            "senseCode", "sensedLimitWatts", "activeLimitWatts", "headroomWatts",
            "connectorAmps", "evenSharePinAmps", "pinRatingAmps", "pinMargin",
            "pinsMonitoredIndividually", "regulatorLossWatts"} <= set(body["trace"][0])
    assert [r["fitted"] for r in body["senseTable"]].count(True) == 1
    assert {"senseCode", "sustainedLimitWatts", "initialLimitWatts",
            "ignoredAboveLimitWatts"} <= set(body["senseTable"][0])
    assert any(r["pinsOverRating"] > 0 for r in body["sharing"])
    assert {"pinAmps", "maxPinAmps", "aboveSensedLimitWatts",
            "visibleToTheCard"} <= set(body["sharing"][0])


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
    """The correct choice gives the power-up limit and the sustained one; the
    trace step the signature beat pins holds both numbers."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    trace = simulate()
    s = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert s.sense_pins_read and s.sense_code == "ground/ground"
    assert right.text.startswith(f"{s.active_limit_watts} W")
    assert f"{s.sensed_limit_watts} W sustained" in right.text
    assert s.connector_watts == 0
    asked = trace[_asking().trace_cursor]
    assert not asked.sense_pins_read and asked.active_limit_watts == 0
    assert "375 W" in q.explanation and "375 W" not in _asking().script
