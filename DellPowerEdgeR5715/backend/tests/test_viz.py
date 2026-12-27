"""The drawing declarations hold against the trace they name."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import BUILDS, simulate
from app.main import app as api


def _response(scenario: str = "backup-night") -> dict:
    return TestClient(api).get(f"/api/backup?scenario={scenario}").json()


def test_viz_declarations_hold_on_every_step_of_every_scenario():
    for scenario in BUILDS:
        assert_viz(_response(scenario), tolerance=0.011)


def test_the_hero_counter_is_zero_on_every_step():
    body = _response()
    hero = body["viz"]["heroCounters"][0]
    assert hero["field"] == "cpuBoundStages" and hero["expected"] == 0
    assert all(s[hero["field"]] == 0 for s in body["trace"])


def test_adding_viz_left_the_trace_alone():
    want = [s.model_dump(by_alias=True, mode="json") for s in simulate()]
    assert _response()["trace"] == want
