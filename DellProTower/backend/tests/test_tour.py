"""The tour against this twin's map and trace; the shared rules live in
``twinkit.testing.assert_tour_invariants``."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app import budget as b
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


def test_tour_invariants():
    assert_tour_invariants(TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID,
                           module=app.tour, public_dir=PUBLIC)


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_is_the_supply_step():
    assert SIGNATURE_STEP_ID == "the-supply-picks-the-card"
    step = STEPS[SIGNATURE_STEP_ID]
    state = simulate()[step.trace_cursor]
    assert state.phase == "supply"
    # The tour beat and the trace step make the same claim, under the same name.
    assert state.label == step.title == "The supply picks the card"
    allowance = b.card_allowance_w(b.DEFAULT_CPU, b.DEFAULT_SUPPLY)
    refused = b.planned_dc_w(b.DEFAULT_CPU, "rtx-5060")
    for level in (1, 3, 5):
        body = TestClient(api).get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == SIGNATURE_STEP_ID]
        for figure in (state.planned_dc_watts, allowance, refused):
            assert f"{figure:g}" in script, (level, figure)
        assert "refuse" in script, level


def test_the_heat_beat_is_full_load_and_quotes_both_supplies():
    step = STEPS["platinum-is-a-number"]
    state = simulate()[step.trace_cursor]
    assert state.phase == "full"
    for level in (1, 3, 5):
        body = TestClient(api).get(f"/api/tour?level={level}").json()
        (script,) = [s["script"] for s in body["tour"]["steps"] if s["id"] == step.id]
        assert f"{state.supply_heat_watts:g}" in script and f"{state.other_supply_heat_watts:g}" in script


def test_the_idle_beat_is_idle():
    assert simulate()[STEPS["idle-below-the-certificate"].trace_cursor].phase == "idle"


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None and {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id


def test_the_question_precedes_the_signature_step_and_quotes_the_arithmetic():
    ids = [s.id for s in TOUR.steps]
    (asking,) = [s for s in TOUR.steps if s.question is not None]
    assert ids.index(asking.id) == ids.index(SIGNATURE_STEP_ID) - 1
    right = next(c for c in asking.question.choices if c.correct)
    assert right.text.startswith(f"{b.card_allowance_w(b.DEFAULT_CPU, b.DEFAULT_SUPPLY):g} W")


def test_endpoint_serves_every_level():
    client = TestClient(api)
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
    assert scripts[1] != scripts[5]
