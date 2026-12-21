"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Aurora's."""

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
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_id_is_this_twins_own():
    assert SIGNATURE_STEP_ID == "a-known-build-closes-the-budget"
    assert SIGNATURE_STEP_ID != "every-fan-blows-in"  # the Area-51's


def test_exterior_first_and_closed_at_the_end():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 9
    assert steps[0].layer_reveal == 0
    assert (steps[0].camera.w, steps[0].camera.h) == (ANATOMY.width, ANATOMY.height)
    assert steps[-1].layer_reveal == 0


def test_the_signature_step_is_the_both_limits_step():
    """The narration and the trace make the same claim at the same moment:
    both parts at their limits, 422 W, 78 W unspent, nothing over."""
    trace = simulate()
    i = STEPS[SIGNATURE_STEP_ID].trace_cursor
    state = trace[i]
    assert state.phase == "both-limits"
    assert state.label == "Both at their limits: 422 W of the 500"
    assert (state.dc_load_watts, state.headroom_watts, state.over_budget_watts) == (422, 78, 0)
    assert state.dc_load_watts == max(s.dc_load_watts for s in trace)


def test_the_signature_script_quotes_the_engines_numbers():
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    client = TestClient(api)
    for level in (1, 3, 5):
        body = client.get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == SIGNATURE_STEP_ID]
        for value in (state.cpu_rail_watts, state.gpu_watts, state.rest_watts,
                      state.dc_load_watts, state.headroom_watts):
            assert str(value) in script, (level, value)
        assert "600" in script and " 0" in script, level
        if level <= 3:
            assert "estimate" in script, level


def test_the_signature_step_frames_the_whole_budget():
    step = STEPS[SIGNATURE_STEP_ID]
    assert {"wall", "psu", "vrm", "cpu", "gpu"} <= set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)
    assert set(step.region_ids) <= set(simulate()[step.trace_cursor].active_regions)


def test_each_beat_is_pinned_to_the_step_that_says_the_same():
    trace = simulate()
    phase = {sid: trace[s.trace_cursor].phase for sid, s in STEPS.items()}
    assert phase == {
        "a-tower-drawn-by-its-watts": "off",
        "one-supply-one-number": "standby",
        "what-nvidia-cannot-see": "desktop",
        "a-game-takes-two-thirds": "game-load",
        "the-regulators-take-a-tenth": "cpu-burst",
        SIGNATURE_STEP_ID: "both-limits",
        "what-the-supply-keeps": "both-limits",
        "the-builds-nobody-lists-a-supply-for": "done",
    }


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    assert longest == STEPS["a-game-takes-two-thirds"].trace_cursor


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


def test_estimates_are_called_estimates_wherever_a_rail_figure_is_spoken():
    """The 202 W rail and the 40 W rest are estimates; a beat for a newcomer
    or a standard reader that speaks the rail says so."""
    client = TestClient(api)
    for level in (1, 3):
        body = client.get(f"/api/tour?level={level}").json()
        for s in body["tour"]["steps"]:
            if "202" in s["script"]:
                assert "estimate" in s["script"] or "assumes" in s["script"], (level, s["id"])


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "a-tower-drawn-by-its-watts"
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


def test_budget_endpoint_serves_the_trace_and_the_builds():
    client = TestClient(api)
    body = client.get("/api/budget?level=1").json()
    assert len(body["trace"]) == len(simulate())
    assert body["introTitle"] and body["intro"]
    assert all(s["overBudgetWatts"] == 0 for s in body["trace"])
    assert all(
        s["cpuRailWatts"] + s["gpuWatts"] + s["restWatts"] + s["headroomWatts"] == 500
        for s in body["trace"]
    )
    assert {"cpuPackageWatts", "vrmLossWatts", "dcLoadWatts", "loadPercent", "efficiencyPercent",
            "wallWatts", "supplyHeatWatts", "buildsWithoutAListedSupply"} <= set(body["trace"][0])
    assert [b["id"] for b in body["builds"]] == ["265f-5060ti", "265f-5070", "265f-5080", "285k-5080"]
    assert {"percentOfSupply", "headroomOnSupplyWatts", "fitsSupply", "listedSupplyWatts",
            "nvidiaMarginWatts"} <= set(body["builds"][0])
    assert len(body["curve"]) == 4 and len(body["sensitivity"]) == 9
    assert client.get("/api/budget?scenario=nope").status_code == 200  # no scenarios: the query is ignored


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


def test_the_answer_is_the_budget_the_signature_step_asserts():
    q = _asking().question
    right = next(c for c in q.choices if c.correct)
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert f"{state.dc_load_watts} W" in right.text and f"{state.headroom_watts} W" in right.text
    for text in registry()[q.explanation].values():
        assert str(state.dc_load_watts) in text and str(state.headroom_watts) in text
