"""The drawing declarations (app/viz.py) hold against the trace they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.main import app as api

TOLERANCE = 0


def _response(query: str = "") -> dict:
    return TestClient(api).get("/api/detect" + query).json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=TOLERANCE)


def test_each_hero_counter_holds_its_expected_value_on_the_first_step():
    """A hero counter is declared with the value it exists to hold. It holds
    it on the first step of the trace, so the reader meets the expected state
    before anything can move it."""
    response = _response()
    for hero in response["viz"]["heroCounters"]:
        assert response["trace"][0][hero["field"]] == hero["expected"], hero["field"]


def test_the_declaration_carries_no_numbers_of_its_own():
    """Every band, total and chart names a trace field; none ships a value
    list, so nothing the reader sees can drift from the trace."""
    viz = _response()["viz"]
    for ledger in viz["ledgers"]:
        for group in ("rows", "totals", "counterfactualRows", "counterfactualTotals"):
            for item in ledger.get(group, []):
                assert item["field"] and item.get("values") is None, item


def test_the_trace_is_unchanged_by_the_declaration():
    """The viz field is additive: the same trace at every reading level's
    numbers, and the declaration itself does not vary with the level."""
    one, five = _response("?level=1"), _response("?level=5")
    assert one["viz"] == five["viz"]
    numeric = lambda r: [
        {k: v for k, v in step.items() if isinstance(v, (int, float))} for step in r["trace"]
    ]
    assert numeric(one) == numeric(five)


def test_the_declaration_holds_on_every_scenario():
    client = TestClient(api)
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert len(ids) > 1
    for scenario in ids:
        assert_viz(_response(f"?scenario={scenario}"), tolerance=TOLERANCE)
