"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the keyboard's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app import cell
from app.anatomy import ANATOMY
from app.engine import CHARGE_PATH, cell_figures, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
BOXES = {r.id: r for r in ANATOMY.regions}
TRACE = simulate()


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


def test_the_signature_id_is_the_one_registered():
    assert SIGNATURE_STEP_ID == "five-seconds-from-the-cutoff"


def test_the_signature_step_pins_the_five_seconds_from_the_cutoff():
    """Narration and trace agree at the same moment: the cell was at its
    cut-off, five seconds of charge went in, and more than a day's energy
    is now above the cut-off."""
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert TRACE[i].phase == "turbo"
    assert TRACE[i].label == "Five seconds on USB-C from the cut-off"
    assert abs(TRACE[i - 1].cell_v - cell.V_CUT) < 1e-9
    assert TRACE[i].step_charge_s == 5.0
    assert TRACE[i].step_usable_added_j == TRACE[i].step_added_j > cell_figures().day_j  # six places
    script = STEPS[SIGNATURE_STEP_ID].script
    assert f"{TRACE[i].step_usable_added_j:.1f} J" in script
    assert f"{TRACE[i].days_left:.1f} days" in script
    assert "820 mA" in script and "twin's 85%" in script


def test_the_signature_step_frames_the_charge_path_and_both_bands_of_the_cell():
    step = STEPS[SIGNATURE_STEP_ID]
    cam = step.camera
    path = [*CHARGE_PATH, "cell-floor", "cell"]
    for rid in path:
        r = BOXES[rid]
        assert cam.x <= r.x + 1e-6 and r.x + r.w <= cam.x + cam.w + 1e-6, rid
        assert cam.y <= r.y + 1e-6 and r.y + r.h <= cam.y + cam.h + 1e-6, rid
    assert set(path) == set(step.region_ids)
    assert set(TRACE[step.trace_cursor].flow_regions) == set(step.region_ids)


def test_the_longest_stage_gets_the_signature_beat():
    longest = max(range(len(TRACE)), key=lambda i: TRACE[i].cycle_cost)
    assert longest == STEPS[SIGNATURE_STEP_ID].trace_cursor
    assert max(TOUR.steps, key=lambda s: s.duration_ms).id == SIGNATURE_STEP_ID


def test_the_counter_beat_is_the_same_five_seconds_from_below_the_cutoff():
    """The beat that answers the signature: same charger, same seconds, and
    the usable band is not lit because nothing reached it."""
    step = STEPS["five-seconds-buy-nothing"]
    s = TRACE[step.trace_cursor]
    assert s.phase == "no-turbo" and s.step_charge_s == 5.0
    assert s.step_usable_added_j == 0.0 and TRACE[s.step - 1].cell_v < cell.V_CUT
    assert "cell" not in step.region_ids and "cell-floor" in step.region_ids
    assert step.camera == STEPS[SIGNATURE_STEP_ID].camera
    ids = list(STEPS)
    assert ids.index("five-seconds-buy-nothing") > ids.index(SIGNATURE_STEP_ID)
    assert "zero usable joules" in step.script


def test_the_drawer_beat_says_it_is_illustrative_at_every_level():
    client = TestClient(api)
    for level in LEVELS:
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        drawer = next(s for s in steps if s["id"] == "a-year-in-a-drawer")
        text = drawer["script"].lower()
        assert "illustrati" in text, level
    assert TRACE[STEPS["a-year-in-a-drawer"].trace_cursor].phase == "drawer"


def test_every_lit_region_is_lit_in_the_trace_at_that_step():
    for step in TOUR.steps:
        assert set(step.region_ids) <= set(TRACE[step.trace_cursor].active_regions), step.id


def test_each_beat_is_pinned_to_the_phase_it_narrates():
    want = {
        "no-battery-inside": "full",
        "the-voltage-falls-all-the-way": "typing",
        "the-leak-takes-a-share": "typing",
        "stopped-at-the-cutoff": "cutoff",
        SIGNATURE_STEP_ID: "turbo",
        "a-year-in-a-drawer": "drawer",
        "five-seconds-buy-nothing": "no-turbo",
        "full-again": "recharge",
    }
    assert {s.id: TRACE[s.trace_cursor].phase for s in TOUR.steps} == want


def test_the_scripts_quote_the_traces_numbers():
    fig = cell_figures()
    assert f"{fig.capacitance_f:.0f} F" in STEPS["no-battery-inside"].script
    assert f"{TRACE[1].cell_v:.2f} V" in STEPS["the-voltage-falls-all-the-way"].script
    assert f"{TRACE[3].leaked_j:.0f} J" in STEPS["the-leak-takes-a-share"].script
    assert f"{fig.below_cutoff_full_j:.0f} J" in STEPS["stopped-at-the-cutoff"].script
    assert f"{TRACE[6].cell_v:.2f} V" in STEPS["a-year-in-a-drawer"].script
    assert f"{TRACE[7].seconds_to_cutoff:.0f} s" in STEPS["five-seconds-buy-nothing"].script
    assert f"{TRACE[8].step_charge_s / 60:.1f}" in STEPS["full-again"].script


def test_cell_figures_are_called_estimates_wherever_the_tour_states_them():
    client = TestClient(api)
    for level in LEVELS:
        steps = client.get(f"/api/tour?level={level}").json()["tour"]["steps"]
        first = steps[0]["script"]
        assert "estimate" in first.lower(), level
        last = steps[-1]["script"]
        assert "estimate" in last.lower(), level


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
    assert base["tour"]["steps"][0]["id"] == "no-battery-inside"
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


def test_charge_endpoint_serves_the_counters_and_the_cell():
    client = TestClient(api)
    body = client.get("/api/charge?level=1").json()
    state = body["trace"][4]
    for key in ("cellV", "storedJ", "usableJ", "belowCutoffJ", "daysLeft",
                "secondsToCutoff", "stepChargeS", "stepAddedJ", "stepUsableAddedJ",
                "startJ", "chargedJ", "energyInJ", "deliveredJ", "converterLossJ",
                "leakedJ", "unaccountedJ", "day", "elapsedMs", "cycleCost",
                "activeRegions", "flowRegions", "mode", "powered"):
        assert key in state, key
    assert state["phase"] == "turbo" and state["stepChargeS"] == 5.0
    assert set(body["cell"]) == {
        "capacitanceF", "vMax", "vCut", "usableFullJ", "usableFullWh",
        "belowCutoffFullJ", "loadUw", "boostEta", "leakKohm", "chargerW",
        "chargerLimitA", "dayJ",
    }
    assert body["introTitle"] and body["intro"]
    assert "estimates" in body["estimateNote"] and body["drawerNote"]


def test_phase_and_level_endpoints_exist():
    client = TestClient(api)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/levels").status_code == 200
    assert client.get("/api/charge?level=9").status_code == 422


def test_the_tour_carries_no_photographs():
    """None are licensed."""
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
    """The correct choice is more than a day, all above the cut-off; the
    trace does exactly that at the step the signature beat pins, and the
    explanation says the figure rests on the twin's estimates."""
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    assert "More than a day" in right.text and "above the cut-off" in right.text
    at = TRACE[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert at.step_usable_added_j > cell_figures().day_j
    assert at.step_usable_added_j < cell_figures().usable_full_j / 10
    asked = TRACE[_asking().trace_cursor]
    assert asked.phase == "cutoff" and asked.usable_j < 1e-6
    assert "twin's estimates" in q.explanation
    assert "Dell" in q.explanation
