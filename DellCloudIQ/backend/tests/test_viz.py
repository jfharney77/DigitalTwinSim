"""The drawing declarations (app/viz.py) hold against the trace they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.main import app as api
from app.viz import VIZ

TOLERANCE = 0


def _response() -> dict:
    return TestClient(api).get("/api/pipeline").json()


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


def test_viz_declarations_hold_on_every_scenario():
    """A failure scenario is a different trace under the same declaration."""
    client = TestClient(api)
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert len(ids) > 1
    for scenario in ids:
        response = client.get("/api/pipeline", params={"scenario": scenario}).json()
        assert_viz(response, tolerance=TOLERANCE)
