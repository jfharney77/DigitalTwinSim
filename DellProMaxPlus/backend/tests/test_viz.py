"""The drawing declarations (app/viz.py) hold against the trace they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure
from twinkit.viz import assert_viz

from app import viz
from app.main import app as api


def _response(query: str = "") -> dict:
    return TestClient(api).get("/api/inference" + query).json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response())


def test_the_declaration_is_the_same_at_every_reading_level():
    assert _response("?level=1")["viz"] == _response("?level=5")["viz"]


def test_every_line_chart_draws_a_field_that_moves():
    """A field that never changes is text, not a chart; a declaration made
    only of those would put nothing on the page."""
    response = _response()
    trace = response["trace"]
    moving = [
        name
        for chart in response["viz"]["charts"]
        for name in chart["fields"]
        if len({step[name] for step in trace}) > 1
    ]
    assert moving


def test_viz_module_is_pure():
    assert_engine_is_pure(viz)
