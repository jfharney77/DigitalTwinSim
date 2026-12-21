"""The drawing declarations hold against the trace they name."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.main import app as api

QUERIES = ("", "?supply=360", "?card=rtx-5060", "?card=rtx-5060&supply=360", "?card=integrated&cpu=i3-14100")


def _response(query: str = "") -> dict:
    return TestClient(api).get("/api/build" + query).json()


def test_viz_declarations_hold_on_every_step():
    for query in QUERIES:
        assert_viz(_response(query), tolerance=0.11)


def test_the_hero_counter_holds_its_expected_value():
    for query in QUERIES:
        response = _response(query)
        for hero in response["viz"]["heroCounters"]:
            assert {s[hero["field"]] for s in response["trace"]} == {hero["expected"]}, query


def test_the_trace_numbers_do_not_change_with_the_level():
    one, five = _response("?level=1"), _response("?level=5")
    numeric = lambda r: [
        {k: v for k, v in step.items() if isinstance(v, (int, float))} for step in r["trace"]
    ]
    assert numeric(one) == numeric(five)
