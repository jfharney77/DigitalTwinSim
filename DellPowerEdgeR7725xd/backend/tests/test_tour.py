import app.tour as tour_module
from app.anatomy import ANATOMY
from app.engine import simulate
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE
from twinkit.testing import assert_tour_invariants


def test_tour_invariants():
    assert_tour_invariants(TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID, module=tour_module)


def test_the_signature_step_points_at_the_step_making_the_same_claim():
    step = next(s for s in TOUR_RESPONSE.tour.steps if s.id == SIGNATURE_STEP_ID)
    assert simulate()[step.trace_cursor].label == "The wire is full and the drives are not"
    assert "3.36" in step.script and simulate()[step.trace_cursor].drive_to_wire_ratio == 3.36


def test_every_step_shows_the_layer_it_lights():
    layers = TOUR_RESPONSE.layers
    for step in TOUR_RESPONSE.tour.steps:
        for rid in step.region_ids:
            assert layers[rid] >= step.layer_reveal, (step.id, rid)
