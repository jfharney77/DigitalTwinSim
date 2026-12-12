"""The narrated tour, checked against this twin's own map and trace."""

from __future__ import annotations

import pathlib

import app.tour
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import registry
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}


def test_tour_invariants():
    assert_tour_invariants(TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID, module=app.tour, public_dir=PUBLIC)


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_the_signature_step_is_the_a2_a3_crossing():
    """Narration and trace make the same claim at the same moment: at 3,000 m
    the A2 and A3 lines meet and the A3 rating is worth nothing."""
    assert SIGNATURE_STEP_ID == "altitude-erases-the-class"
    state = simulate()[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "crossing"
    assert state.label == "A2 meets A3 at 3,000.0 m: A3 buys 0.00 °C"
    assert state.extended_rating_worth_c == 0.0 and state.ceiling_a2_c == state.ceiling_a3_c == 28.0
    for text in (STEPS[SIGNATURE_STEP_ID].script, state.description):
        assert "3,000" in text and "28.00" in text


def test_the_beats_quote_the_trace():
    trace = simulate()
    assert f"{trace[STEPS['denver'].trace_cursor].extended_rating_worth_c:.2f}" in STEPS["denver"].script
    assert trace[STEPS["the-top-of-the-range"].trace_cursor].phase == "top"


def test_layers_peel_from_the_box_to_what_the_tables_rate():
    layers = layer_map(ANATOMY)
    assert layers["cpu1"] == layers["dimms-cpu2"] == 1 and layers["drives"] == 0
    assert TOUR.steps[0].layer_reveal == 0 and TOUR.steps[-1].layer_reveal == 0


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, step.id
        assert {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id
