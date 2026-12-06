"""The drawing declarations (app/viz.py) hold against the traces they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

import pytest
from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api

ENDPOINT = "/api/cooling"
TOLERANCE = 0
ORDERS = ["", "?cpu=9015", "?cpu=9575F", "?cpu=9965&chassis=8xe3s", "?cpu=9115&chassis=no-bp&ashrae=A3"]


def _response(query: str = "") -> dict:
    return TestClient(api).get(ENDPOINT + query).json()


@pytest.mark.parametrize("query", ORDERS)
def test_viz_declarations_hold_on_every_step(query):
    assert_viz(_response(query), tolerance=TOLERANCE)


@pytest.mark.parametrize("query", ORDERS)
def test_the_declaration_draws_the_heat_ledger(query):
    viz = _response(query)["viz"]
    (ledger,) = viz["ledgers"]
    sinks = {row["to"] for row in ledger["rows"]}
    assert sinks == {"Liquid", "Air"}
    assert {t["node"] for t in ledger["totals"]} == {"Processors", "Liquid", "Air"}
    assert viz["charts"]


def test_only_a_liquid_order_draws_the_no_cold_plate_counterfactual():
    liquid = _response()["viz"]["ledgers"][0]
    assert liquid["counterfactualRows"] and liquid["counterfactualLabel"]
    assert {row["to"] for row in liquid["counterfactualRows"]} == {"Air"}
    air = _response("?cpu=9015")["viz"]["ledgers"][0]
    assert air["counterfactualRows"] == [] and air["counterfactualLabel"] == ""


def test_a_refused_order_declares_nothing_to_draw():
    for query in ("?cpu=9455", "?cpu=9355&ashrae=A3"):
        response = _response(query)
        assert response["order"]["refused"]
        assert response["viz"]["ledgers"] == [] and response["viz"]["charts"] == []
        assert response["viz"]["timeline"] is not None


def test_adding_viz_left_the_trace_alone():
    """The field is additive: the served trace is still the engine's own."""
    want = [state.model_dump(by_alias=True, mode="json") for state in simulate()]
    assert _response()["trace"] == want


def test_a_chart_that_never_moves_is_not_drawn_as_the_only_chart():
    """A constant series is printed as text by TraceCharts. At least one
    declared line or stack has to vary, or the charts show nothing."""
    response = _response()
    varying = [
        name
        for chart in response["viz"]["charts"]
        for name in chart["fields"]
        if len({step[name] for step in response["trace"]}) > 1
    ]
    assert varying
