"""The narrated tour, checked against this twin's own map and trace."""

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE
from twinkit.oneidea_checks import assert_tour
from twinkit.testing import assert_tour_invariants


def test_tour_invariants():
    assert_tour_invariants(TOUR_RESPONSE, ANATOMY, simulate(), SIGNATURE_STEP_ID, module=app.tour)


def test_the_signature_beat_answers_the_question_and_a_later_one_shows_the_price():
    assert_tour(TOUR_RESPONSE, simulate(), ANATOMY, ACT_PHASE, SIGNATURE_STEP_ID, registry())


def test_the_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == [s.id for s in TOUR_RESPONSE.tour.steps]
