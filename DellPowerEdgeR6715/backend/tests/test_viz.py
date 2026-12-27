"""The drawing declarations (app/viz.py) hold against the trace they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api

ENDPOINT = "/api/populate"
TOLERANCE = 0


def _response() -> dict:
    return TestClient(api).get(ENDPOINT).json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=TOLERANCE)


def test_the_declaration_draws_something():
    viz = _response()["viz"]
    assert viz["ledgers"] or viz["charts"]


def test_adding_viz_left_the_trace_alone():
    """The field is additive: the served trace is still the engine's own."""
    want = [state.model_dump(by_alias=True, mode="json") for state in simulate()]
    assert _response()["trace"] == want


def test_a_chart_that_never_moves_is_not_drawn_as_the_only_chart():
    """A constant series is printed as text by TraceCharts. At least one
    declared line or stack has to vary, or the charts show nothing."""
    response = _response()
    charts = response["viz"]["charts"]
    if not charts:
        return
    varying = [
        name
        for chart in charts
        for name in chart["fields"]
        if len({step[name] for step in response["trace"]}) > 1
    ]
    assert varying


def test_the_slot_ledger_is_drawn_as_a_stack_that_sums_to_24():
    response = _response()
    stacks = [c for c in response["viz"]["charts"] if c["kind"] == "stack"]
    assert len(stacks) == 1 and stacks[0]["total"] == "slotsTotal"
    for step in response["trace"]:
        assert sum(step[f] for f in stacks[0]["fields"]) == step["slotsTotal"] == 24
