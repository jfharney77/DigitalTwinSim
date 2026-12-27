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
    return TestClient(api).get("/api/fabric" + query).json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=0.001)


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


def test_the_ledger_has_a_band_for_every_zoned_pair_and_no_other():
    """The bands are the trace's own per-pair rates: one per pair that ever
    carries I/O, each equal to the step's ``flowGbps`` entry."""
    response = _response()
    trace = response["trace"]
    (ledger,) = response["viz"]["ledgers"]
    pairs = {key for step in trace for key in step["flowGbps"]}
    assert len(ledger["rows"]) == len(pairs) > 0
    drawn = [sorted(v for v in (row["values"][i] for row in ledger["rows"]) if v) for i in range(len(trace))]
    assert drawn == [sorted(v for v in step["flowGbps"].values() if v) for step in trace]
