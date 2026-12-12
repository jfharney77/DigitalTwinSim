"""The narrated tour, checked against this twin's own map and trace."""

from __future__ import annotations

import pathlib

import app.tour
from app.anatomy import ANATOMY
from app.engine import build_model, simulate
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


def test_the_signature_step_is_the_rules_step():
    """Narration and trace make the same claim at the same moment: Dell's
    A3/A4 list names the processor and the BOSS-N1, and the build keeps A2."""
    assert SIGNATURE_STEP_ID == "the-room-takes-the-parts"
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "rules"
    assert state.label == "Dell's A3/A4 list: the 95 W processor and the BOSS-N1 boot module hold this build to A2"
    assert {"cpu", "boss"} <= set(state.active_regions)
    assert {"cpu", "boss"} <= set(STEPS[SIGNATURE_STEP_ID].region_ids)
    for text in (STEPS[SIGNATURE_STEP_ID].script, state.description):
        assert "BOSS-N1" in text and "80 W" in text.replace("80 watts", "80 W")


def test_the_crossing_beats_quote_the_trace():
    trace = simulate()
    m = build_model()
    a2 = trace[STEPS["out-of-its-rating"].trace_cursor]
    assert "build's own A2 ceiling" in a2.label
    assert f"{a2.hours_since_cooling_stopped:.2f}" in STEPS["out-of-its-rating"].script
    a3 = trace[STEPS["what-the-warm-room-would-have-bought"].trace_cursor]
    assert "A3 ceiling" in a3.label
    assert m.highest_class == "A2"


def test_layers_peel_from_the_box_to_the_parts_the_room_judges():
    layers = layer_map(ANATOMY)
    assert layers["cpu"] == layers["boss"] == 1 and layers["drives"] == 0
    assert TOUR.steps[0].layer_reveal == 0 and TOUR.steps[-1].layer_reveal == 0


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, step.id
        assert {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id
