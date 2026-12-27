"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the 800 VDC twin's."""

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
    assert SIGNATURE_STEP_ID == "same-megawatt-fewer-amps"


def test_six_to_nine_beats_exterior_first():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    first = steps[0]
    assert first.layer_reveal == 0
    assert (first.camera.w, first.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_pins_the_megawatt():
    """The narration and the trace make the same claim at the same moment
    (compared by label): one megawatt, 1,250 A against 18,519 A."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.phase == "load"
    assert state.label == "One megawatt on the busbar: 1,250 A, not 18,519 A"
    assert state.busbar_watts == 1_000_000
    assert (state.busbar_amps, state.cf_busbar_amps) == (1250.0, 18518.5)
    for token in ("1,250", "18,519"):
        assert token in step.script, token


def test_the_signature_step_shows_both_busbars():
    """The real busbar and the ghost drawn to scale beside it are lit and
    fully on camera."""
    step = STEPS[SIGNATURE_STEP_ID]
    lit = set(step.region_ids)
    assert {"rack-busbar", "ghost-busbar"} <= lit
    boxes = {r.id: r for r in ANATOMY.regions}
    cam = step.camera
    for rid in lit:
        r = boxes[rid]
        assert cam.x <= r.x and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert step.layer_reveal == max(layer_map(ANATOMY).values())


def test_the_no_shelf_beat_pins_the_hero_counter():
    trace = simulate()
    step = STEPS["no-power-shelf-in-the-rack"]
    state = trace[step.trace_cursor]
    assert state.phase == "rack"
    assert state.in_rack_ac_dc_conversions == 0
    assert state.cf_in_rack_ac_dc_conversions == 1
    assert "ghost-shelf" in step.region_ids


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["direct-current-has-no-zero"].trace_cursor


def test_the_rectifier_beat_comes_before_any_rack_beat():
    assert (
        STEPS["ac-ends-at-the-perimeter"].trace_cursor
        < STEPS["no-power-shelf-in-the-rack"].trace_cursor
    )
    assert simulate()[STEPS["ac-ends-at-the-perimeter"].trace_cursor].phase == "rectify"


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
    assert base["tour"]["steps"][0]["id"] == "a-megawatt-rack"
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


def test_the_tour_says_announced_at_both_ends():
    client = TestClient(api)
    for level in (1, 3, 5):
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        for s in (steps[0], steps[-1]):
            assert "announced" in s["script"].lower(), (level, s["id"])


def test_the_powerpath_endpoint_serves_trace_and_both_ledgers():
    client = TestClient(api)
    body = client.get("/api/powerpath").json()
    assert len(body["trace"]) == len(simulate())
    assert [r["id"] for r in body["ledger"]][0] == "mv-rectifier"
    assert len(body["cfLedger"]) == 8 and len(body["ledger"]) == 5
    for rows in (body["ledger"], body["cfLedger"]):
        assert rows[0]["inWatts"] == rows[-1]["outWatts"] + sum(r["lossWatts"] for r in rows)
    assert body["arithmetic"]["busVolts"] == 800
    assert body["introTitle"] and body["intro"]
    assert client.get("/api/powerpath?level=1").json()["intro"] != body["intro"]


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


def test_the_answer_is_the_arithmetic_the_signature_step_shows():
    """The correct choice quotes the two currents in the pinned trace step's
    label, and their ratio is the 800/54 it calls about fifteen."""
    reg = registry()
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "1,250 A" in state.label and "18,519 A" in state.label
    assert "1,250 amps" in right.text and "18,519 amps" in right.text
    assert round(800 / 54) == 15 and "fifteen" in right.text
    assert round(1_000_000 / 800) == 1250 and round(1_000_000 / 54) == 18519
    described = reg[state.description][3]
    assert "about 15 kg of copper against about 221 kg" in described
    for text in reg[q.explanation].values():
        assert "1,250" in text and "18,519" in text and "221" in text
