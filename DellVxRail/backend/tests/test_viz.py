"""The drawing declarations (app/viz.py) hold against the trace they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.main import app as api
from app.viz import VIZ


def _response() -> dict:
    return TestClient(api).get("/api/firstrun").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response())


def test_each_hero_counter_holds_its_expected_value_on_every_step():
    """A hero counter is declared with the value it exists to hold, and the
    happy path never moves it."""
    response = _response()
    for hero in response["viz"]["heroCounters"]:
        for step in response["trace"]:
            assert step[hero["field"]] == hero["expected"], hero["field"]


def test_the_declaration_adds_no_numbers_of_its_own():
    """Rows, totals and charts name trace fields; none carries literal values."""
    for ledger in VIZ.ledgers:
        for item in [*ledger.rows, *ledger.totals]:
            assert item.field and item.values is None
    assert VIZ.charts or VIZ.ledgers


def test_the_trace_is_unchanged_by_the_declaration():
    """viz is additive: every level serves the same declaration and the trace
    keeps its steps."""
    client = TestClient(api)
    base = client.get("/api/firstrun").json()
    for level in (1, 5):
        other = client.get("/api/firstrun", params={"level": level}).json()
        assert other["viz"] == base["viz"]
        assert len(other["trace"]) == len(base["trace"])


def test_the_node_add_scenario_draws_the_same_fields():
    """Both scenarios serve FirstRunState, so the one declaration holds on both."""
    assert_viz(TestClient(api).get("/api/firstrun", params={"scenario": "node-add-mismatch"}).json())
