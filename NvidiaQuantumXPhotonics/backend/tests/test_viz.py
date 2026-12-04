"""The drawing declarations (app/viz.py) hold against the trace they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.main import app as api


def _response() -> dict:
    return TestClient(api).get("/api/lightpath").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response())


def test_each_hero_counter_holds_its_expected_value_or_the_trace_says_why():
    """A hero counter is declared with the value it exists to hold. It holds
    it on the first step of the trace, so the reader meets the expected state
    before anything can move it."""
    response = _response()
    for hero in response["viz"]["heroCounters"]:
        assert response["trace"][0][hero["field"]] == hero["expected"], hero["field"]
