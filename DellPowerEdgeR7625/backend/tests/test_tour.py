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


def test_the_signature_step_is_the_second_socket_step():
    """Narration and trace make the same claim at the same moment: the second
    processor brings the DIMM sockets, slots and configurations wired to it."""
    assert SIGNATURE_STEP_ID == "the-socket-owns-the-slots"
    trace = simulate()
    state = trace[STEPS[SIGNATURE_STEP_ID].trace_cursor]
    assert state.phase == "second-socket"
    assert state.label == "The second processor: 24 DIMM slots, 15 riser configurations, slots on both sockets"
    assert {"cpu2", "dimms-cpu2"} <= set(state.active_regions)
    assert {"cpu2", "dimms-cpu2"} <= set(STEPS[SIGNATURE_STEP_ID].region_ids)
    for text in (STEPS[SIGNATURE_STEP_ID].script, state.description):
        assert "24" in text and "15" in text


def test_the_beats_quote_the_trace():
    trace = simulate()
    assert trace[STEPS["the-gpus-are-refused"].trace_cursor].build.refused
    assert not trace[STEPS["the-gpus-go-in"].trace_cursor].build.refused
    room = trace[STEPS["the-room-takes-them-back"].trace_cursor]
    assert f"{room.blocking_rules} rows" in STEPS["the-room-takes-them-back"].script


def test_layers_peel_from_the_box_to_what_a_socket_owns():
    layers = layer_map(ANATOMY)
    assert layers["cpu2"] == layers["dimms-cpu1"] == layers["riser3"] == 1 and layers["drives"] == 0
    assert TOUR.steps[0].layer_reveal == 0 and TOUR.steps[-1].layer_reveal == 0


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, step.id
        assert {1, 3, 5} <= set(variants), step.id
        assert len(variants[1]) > len(variants[5]), step.id
