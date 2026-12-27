"""The drawing declarations (app/viz.py) hold against the trace they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.main import app as api
from app.viz import VIZ

TOLERANCE = 0


def _response(scenario: str | None = None) -> dict:
    query = f"?scenario={scenario}" if scenario else ""
    return TestClient(api).get(f"/api/expand{query}").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=TOLERANCE)


def test_viz_is_served_and_adds_nothing_to_the_trace():
    """The declaration names trace fields; it carries no numbers of its own,
    and a trace step gains no key from it."""
    response = _response()
    assert response["viz"] == VIZ.model_dump(by_alias=True)
    for ledger in response["viz"]["ledgers"]:
        for row in ledger["rows"] + ledger["totals"]:
            assert row["field"] and row["values"] is None
    assert "viz" not in response["trace"][0]


def test_something_is_actually_drawn():
    """At least one declared line field changes over the trace, or a ledger
    or stack is declared: a viz of constants would draw nothing."""
    response = _response()
    trace, viz = response["trace"], response["viz"]
    varying = [
        f for chart in viz["charts"] for f in chart["fields"]
        if any(step[f] != trace[0][f] for step in trace)
    ]
    assert varying or viz["ledgers"]


def test_the_ledger_closes_in_the_counterfactual_too():
    assert_viz(_response("single-node"), tolerance=TOLERANCE)


def test_the_stack_is_the_conservation_identity():
    """The stacked chart's two bands are the two pools and its total is the
    data in the namespace, so the drawing cannot show data lost in a move."""
    stack = next(c for c in VIZ.charts if c.kind == "stack")
    assert stack.fields == ["usedF600Tb", "usedF910Tb"] and stack.total == "usedTb"
    for step in _response()["trace"]:
        assert step["usedF600Tb"] + step["usedF910Tb"] == step["usedTb"]
