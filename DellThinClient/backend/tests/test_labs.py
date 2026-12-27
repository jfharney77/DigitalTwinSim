"""The graded lab (DCI-289): shared invariants, and the facts its lesson rests on."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

import app.labs as labs_module
from app import latency as M
from app.labs import (
    EXPLAINS,
    GAMING_ATTEMPTS,
    JUST_PASSING_MOVE_KM,
    LABS,
    LAB_DISTANCE_KM,
    REFERENCE_SOLUTIONS,
    TYPING_BUDGET_MS,
    grade_inputs,
    measure,
)
from app.latency_panel import LATENCY
from app.leveling import registry
from app.main import app as api
from app.models import LatencyLabInputs
from twinkit.labs import Lab, grade
from twinkit.testing import assert_lab_invariants

CLIENT = TestClient(api)
LAB = LABS[0].id


def test_lab_invariants():
    assert_lab_invariants(
        LABS, grade_inputs, REFERENCE_SOLUTIONS,
        explain_ids=[e.id for e in EXPLAINS], registry=registry(),
        parse_start=LatencyLabInputs.model_validate, gaming_attempts=GAMING_ATTEMPTS,
        module=labs_module,
    )


def test_the_start_is_the_twins_own_estimates_at_the_vendor_default():
    start = LatencyLabInputs()
    assert [start.input_ms, start.render_ms, start.encode_ms, start.decode_ms] == [p.ms for p in M.PARTS]
    assert start.jitter_ms == M.JITTER_MS and start.route_factor == M.ROUTE_FACTOR
    assert start.fps == 30 == min(v.fps for v in M.VENDOR_FRAME_RATES if v.fps)
    assert start.distance_km == LAB_DISTANCE_KM
    assert TYPING_BUDGET_MS == 50.0


def test_the_lab_agrees_with_the_panels_worked_answer():
    """The panel's 1,200 km answer (46.7 to 38.3 ms, no jitter) plus 5 ms."""
    w = LATENCY.worked
    start = measure(LatencyLabInputs())
    ref = measure(REFERENCE_SOLUTIONS[LAB])
    assert abs(start["keyToPixelMs"] - (w.rtt_slow_ms + M.JITTER_MS)) < 0.01
    assert abs(ref["keyToPixelMs"] - (w.rtt_fast_ms + M.JITTER_MS)) < 0.01
    assert start["keyToPixelMs"] == 51.67 and ref["keyToPixelMs"] == 43.33
    assert abs((start["keyToPixelMs"] - ref["keyToPixelMs"]) - w.saved_ms) < 0.01


def test_the_start_fails_only_on_the_budget():
    r = grade_inputs(LAB, LatencyLabInputs())
    assert [c.id for c in r.criteria if not c.passed] == ["typing-budget"]


def test_both_answers_pass_and_the_move_is_the_dearer_one():
    """At 30 fps the budget reaches 1,088.9 km, so the least move is a bare
    pass; the frame rate moves nothing and earns full marks."""
    reach = M.reach_km(TYPING_BUDGET_MS, M.fixed_ms(fps=30), M.JITTER_MS)
    assert abs(reach - 1088.889) < 1e-3
    o = LABS[0].objective
    assert (o.par, o.worst, o.direction) == (0.0, 111.1, "minimize") and JUST_PASSING_MOVE_KM == 111.1
    for km in (1088.9, 1000, 0):
        r = grade_inputs(LAB, LatencyLabInputs(distance_km=km))
        assert r.passed and r.score == 70, km
    assert not grade_inputs(LAB, LatencyLabInputs(distance_km=1090)).passed
    ref = grade_inputs(LAB, REFERENCE_SOLUTIONS[LAB])
    assert ref.score == 100 and ref.metrics["desktopMovedKm"] == 0


def test_the_least_frame_rate_that_passes_at_1200_km():
    """34 fps is already enough (wait 14.7 ms); 33 is not."""
    assert grade_inputs(LAB, LatencyLabInputs(fps=34)).passed
    assert not grade_inputs(LAB, LatencyLabInputs(fps=33)).passed


def test_every_line_carries_its_explain_equation_verbatim():
    eq = {e.id: e.equation for e in EXPLAINS}
    for line in [*LABS[0].criteria, LABS[0].objective]:
        assert line.equation == eq[line.explain_id]


def test_the_fibre_prose_states_the_arithmetic():
    """1.5 ms per 100 km of map (1 ms per 100 km is cable, not map)."""
    assert M.network_ms(100) == pytest.approx(1.5)
    fibre = next(e for e in EXPLAINS if e.id == "fibre")
    assert "100 km on the map adds 1.5 ms" in fibre.explanation


@pytest.mark.parametrize("name", ["a faster codec than the estimate", "no allowance for slow packets", "a straight cable"])
def test_each_constraint_closes_a_real_dodge(name):
    """Without its own line, each of these would pass."""
    r = grade_inputs(LAB, GAMING_ATTEMPTS[LAB][name])
    assert r.metrics["keyToPixelMs"] <= TYPING_BUDGET_MS


def test_every_gaming_attempt_fails_on_its_own_line():
    expected = {
        "zero frames, an idle host": {"frames-sent", "typing-budget"},
        "move only 100 km": {"typing-budget"},
        "a 120 fps host": {"fps-ceiling"},
        "a faster codec than the estimate": {"parts-kept"},
        "no allowance for slow packets": {"jitter-kept"},
        "a straight cable": {"route-kept"},
        "a slower host than the default": {"frames-sent"},
    }
    got = {
        name: {c.id for c in grade_inputs(LAB, inp).criteria if not c.passed}
        for name, inp in GAMING_ATTEMPTS[LAB].items()
    }
    assert got == expected


def test_an_idle_host_delivers_no_work():
    m = measure(LatencyLabInputs(fps=0))
    assert m["framesPerS"] == 0 and m["keyToPixelMs"] > TYPING_BUDGET_MS


def test_every_criterion_metric_is_measured():
    m = measure(LatencyLabInputs())
    for c in LABS[0].criteria:
        assert c.metric in m
    assert LABS[0].objective.metric in m


def test_grading_needs_only_data():
    """A Lab dumped to JSON plus the metrics is the whole grading spec."""
    lab = Lab.model_validate(json.loads(LABS[0].model_dump_json()))
    for inp in [LatencyLabInputs(), REFERENCE_SOLUTIONS[LAB]]:
        assert grade(lab, measure(inp)).model_dump() == grade_inputs(LAB, inp).model_dump()


def test_api():
    labs = CLIENT.get("/api/labs").json()
    assert [l["id"] for l in labs] == [LAB]
    assert labs[0]["start"]["fps"] == 30 and labs[0]["start"]["distanceKm"] == 1200
    ok = CLIENT.post(f"/api/labs/{LAB}/grade", json=REFERENCE_SOLUTIONS[LAB].model_dump(by_alias=True)).json()
    assert ok["passed"] is True and ok["score"] == 100
    bad = CLIENT.post(f"/api/labs/{LAB}/grade", json={}).json()
    assert bad["passed"] is False
    assert CLIENT.post("/api/labs/nope/grade", json={}).status_code == 404
    assert {e["id"] for e in CLIENT.get("/api/explain").json()} == {e.id for e in EXPLAINS}
    novice = CLIENT.get("/api/labs?level=1").json()[0]["goal"]["statement"]
    assert novice != labs[0]["goal"]["statement"]


def test_no_solution_is_served():
    body = CLIENT.get("/api/labs").text
    assert '"fps":60.0' not in body.replace(" ", "")
    for lv in (1, 3, 5):
        assert "REFERENCE" not in CLIENT.get(f"/api/labs?level={lv}").text
