"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the monitor's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import PANEL_PIXELS, simulate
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


def test_the_signature_step_pins_the_four_way_split():
    """Narration and trace agree at the same moment: four computers shown on
    four regions that sum to the panel, with no dock and one monitor."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert trace[i].phase == "four"
    assert trace[i].label == "Four computers, one panel — 2 x 2"
    assert trace[i].sources_shown == 4 and trace[i - 1].sources_shown == 2
    assert trace[i].pixels_assigned == PANEL_PIXELS
    assert trace[i].docks_on_desk == 0 and trace[i].extra_monitors == 0
    assert trace[i].cables_to_monitor == 7
    assert "15,728,640" in STEPS[SIGNATURE_STEP_ID].script


def test_the_signature_step_shows_the_whole_desk_with_nothing_peeled():
    step = STEPS[SIGNATURE_STEP_ID]
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert step.layer_reveal == 0
    kinds = {BOXES[r].kind for r in step.region_ids}
    assert {"source", "panel"} <= kinds
    assert sum(BOXES[r].kind == "source" for r in step.region_ids) == 4
    assert sum(BOXES[r].kind == "panel" for r in step.region_ids) == 4


def test_the_signature_step_is_the_longest_stage():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor


def test_one_cable_then_two_cables_then_four_computers():
    """The tour tells it in the order the twin argues it."""
    ids = list(STEPS)
    assert ids.index("one-cable-for-the-first") < ids.index("two-cables-for-the-rest")
    assert ids.index("two-cables-for-the-rest") < ids.index(SIGNATURE_STEP_ID)
    trace = simulate()
    one = trace[STEPS["one-cable-for-the-first"].trace_cursor]
    two = trace[STEPS["two-cables-for-the-rest"].trace_cursor]
    assert one.cables_to_monitor == 1 and one.kvm_owner == "pc-a"
    assert two.cables_to_monitor == 3 and two.sources_shown == 1


def test_the_keyboard_beat_is_pinned_to_a_step_where_power_and_keyboard_differ():
    s = simulate()[STEPS["keyboard-moves-power-stays"].trace_cursor]
    holder = next(x for x in s.sources if x.has_keyboard)
    assert holder.charge_watts == 0
    assert any(x.charge_watts > 0 and not x.has_keyboard for x in s.sources)


def test_lit_regions_are_lit_in_the_trace_at_that_moment():
    trace = simulate()
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(trace[step.trace_cursor].active_regions), step.id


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
    assert base["tour"]["steps"][0]["id"] == "a-monitor-with-a-desk-inside"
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


def test_vendor_figures_are_always_attributed():
    """Any beat, at any level, that quotes 140 W, 430 W or four PCs says
    whose figure it is."""
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            text = s["script"]
            for needle in ("140 W", "140 watts", "430 W", "430 watts", "up to four PCs"):
                if needle in text:
                    assert "Dell" in text, (level, s["id"], needle)


def test_desk_endpoint_serves_the_hero_counters_and_the_ledgers():
    client = TestClient(api)
    body = client.get("/api/desk?level=1").json()
    state = body["trace"][7]
    for key in ("docksOnDesk", "extraMonitors", "keyboardsOnDesk", "cfMonitors",
                "cfDocks", "cfKeyboards", "sourcesConnected", "sourcesShown",
                "layout", "cablesToMonitor", "pixelsAssigned", "regionOwners",
                "kvmOwner", "pdContractWatts", "displayWatts", "hostWatts",
                "downstreamWatts", "lossWatts", "wallWatts", "sources",
                "elapsedMs", "cycleCost", "activeRegions"):
        assert key in state, key
    for key in ("regionWidthPx", "regionHeightPx", "pixels", "rawGbps", "linkGbps",
                "compressionNeeded", "hasKeyboard", "chargeWatts", "cables"):
        assert key in state["sources"][0], key
    assert state["docksOnDesk"] == 0 and state["pixelsAssigned"] == 15_728_640
    assert body["panelPixels"] == 15_728_640 and body["refreshHz"] == 120
    assert body["pdWatts"] == 140.0 and body["maxWallWatts"] == 430.0
    assert [r["layout"] for r in body["layouts"]] == ["1x1", "2x1", "2x2", "4x1"]
    assert "dp14Compression" in body["layouts"][0]
    assert body["introTitle"] and body["intro"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/desk?level=9").status_code == 422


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
    assert "3072 x 1280" in right.text
    assert "15,728,640" in q.explanation
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert "4 x 3,932,160 = 15,728,640" in state.description
    for wrong in (c for c in q.choices if not c.correct):
        assert "3072 x 1280" not in wrong.text
