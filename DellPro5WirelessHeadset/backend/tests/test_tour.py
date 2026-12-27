"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the headset's."""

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


def test_the_signature_step_pins_the_swap():
    """Narration and trace agree at the same moment: the pack that reached
    80 % comes out, and no headset is replaced."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "swap"
    assert trace[i].label == "The pack comes out and the headset stays"
    assert trace[i].label == STEPS[SIGNATURE_STEP_ID].title
    assert trace[i].capacity_pct == trace[i - 1].capacity_pct
    assert abs(trace[i].capacity_pct - 80) < 1e-3
    assert trace[i].headsets_replaced == 0
    assert (trace[i].packs_fitted, trace[i + 1].packs_fitted) == (1, 2)


def test_the_signature_step_frames_both_packs():
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    for rid in ("spare-pack", "pack"):
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(step.region_ids) == {"spare-pack", "pack"}
    assert set(simulate()[step.trace_cursor].flow_regions) == set(step.region_ids)


def test_the_eighty_percent_beat_comes_just_before_the_signature():
    ids = list(STEPS)
    assert ids.index("eighty-percent") == ids.index(SIGNATURE_STEP_ID) - 1
    before = simulate()[STEPS["eighty-percent"].trace_cursor]
    assert before.phase == "faded" and before.packs_fitted == 1


def test_the_longest_stage_gets_the_signature_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_lit_regions_are_lit_in_the_trace_at_that_step():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


def test_the_charging_beat_is_pinned_to_the_charging_step():
    s = simulate()[STEPS["charge-goes-back-in"].trace_cursor]
    assert s.charging and set(s.flow_regions) == {"usb-c", "pack"}


def test_the_warranty_beat_is_pinned_to_year_three():
    s = simulate()[STEPS["age-takes-more-than-use"].trace_cursor]
    assert s.phase == "warranty" and s.calendar_fade_mah > s.cycle_fade_mah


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
    assert base["tour"]["steps"][0]["id"] == "a-headset-drawn-around-its-battery"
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


def test_any_beat_that_states_a_fade_says_whose_estimate_it_is():
    """At every level, a beat that quotes a faded capacity or the years to
    get there says it is an estimate or the twin's."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            if "80 %" in text or "87 %" in text or "86.9 %" in text:
                assert "estimate" in text or "twin" in text or "assum" in text, (level, s["id"])


def test_no_beat_states_a_price_or_a_procedure_for_the_pack():
    client = TestClient(api)
    for level in LEVELS:
        for s in client.get(f"/api/tour?level={level}").json()["tour"]["steps"]:
            assert "$" not in s["script"], (level, s["id"])


def test_pack_endpoint_serves_the_ledger_the_line_and_the_figures():
    client = TestClient(api)
    body = client.get("/api/pack?level=1").json()
    state = body["trace"][5]
    for key in ("capacityMah", "cycleFadeMah", "calendarFadeMah", "ratedMah", "capacityPct",
                "cyclesUsed", "listenAncOffH", "listenAncOnH", "talkAncOffH", "talkAncOnH",
                "packsFitted", "headsetsReplaced", "headsetYears", "packYears", "charging",
                "inWarranty", "flowRegions", "elapsedDays", "cycleCost", "activeRegions"):
        assert key in state, key
    assert (state["phase"], state["ratedMah"], state["capacityMah"]) == ("faded", 750.0, 600.0)
    assert [r["id"] for r in body["line"]] == ["wl327", "wl527", "wl727", "wl5024"]
    assert {f["basis"] for f in body["figures"]} == {"dell", "derived", "assumed"}
    assert "2026-12-18" in body["lineNote"] and "Dell publishes no cycle life" in body["figuresNote"]
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/pack?level=9").status_code == 422


def test_the_tour_carries_no_photographs():
    """None are licensed. (The template's test that a step shows a photo only
    of something it lights was deleted with the template's photographs.)"""
    assert TOUR_RESPONSE.tour.photos == []
    assert app.tour.PHOTO_REGIONS == {}
    assert all(s.photo_id is None for s in TOUR.steps)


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
    """The correct choice is the pack alone with no headset replaced; the
    trace does exactly that at the step the signature beat pins, and the
    explanation says which part is Dell's and which the twin's."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "pack only" in right.text and "no headset is replaced" in right.text
    trace = simulate()
    at = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert at.phase == "swap" and at.headsets_replaced == 0
    asked = trace[_asking().trace_cursor]
    assert asked.phase == "faded"
    assert "Battery Replaceable: Yes" in q.explanation and "HB727" in q.explanation
    assert "twin's estimate" in q.explanation
