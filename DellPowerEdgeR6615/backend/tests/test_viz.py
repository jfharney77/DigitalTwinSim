"""The drawing declarations hold against every trace they name."""

import pytest
from fastapi.testclient import TestClient

from app.engine import SCENARIOS, simulate
from app.main import app as api
from twinkit.viz import assert_viz


@pytest.mark.parametrize("scenario", [s.id for s in SCENARIOS])
def test_viz_declarations_hold_on_every_step(scenario):
    body = TestClient(api).get(f"/api/populate?scenario={scenario}").json()
    assert_viz(body, tolerance=0.11)
    assert body["trace"] == [s.model_dump(by_alias=True, mode="json") for s in simulate(scenario)]
