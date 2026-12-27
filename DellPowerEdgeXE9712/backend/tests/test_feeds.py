"""TI-080: what a lost supply, shelf or feed leaves of the rack's power."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.feeds
from app.engine import simulate
from app.feeds import FAILURES, evaluate, feeds, minimum_shelves
from app.main import app as api
from twinkit.testing import assert_engine_is_pure

client = TestClient(api)


def test_the_load_is_the_trace_peak():
    assert app.feeds.LOAD_WATTS == 120_000 == max(s.power_watts for s in simulate())


@pytest.mark.parametrize(
    "failure, shelves", [("none", 4), ("supply", 4), ("shelf", 5), ("feed", 8)]
)
def test_minimum_shelves(failure, shelves):
    assert minimum_shelves(failure) == shelves
    assert evaluate(failure, shelves=shelves).shortfall_watts == 0
    assert evaluate(failure, shelves=shelves - 1).shortfall_watts > 0


def test_six_shelves_losing_a_feed():
    r = evaluate("feed", shelves=6, split_a=3)
    assert (r.usable_watts, r.shortfall_watts, r.lost_feed) == (99_000, 21_000, "A")
    assert r.shed_share == pytest.approx(0.175)


def test_one_supply_costs_one_supply_not_a_shelf():
    whole = evaluate("none").usable_watts
    assert whole - evaluate("supply").usable_watts == 5_500


@pytest.mark.parametrize("split_a, lost", [(5, "A"), (1, "B"), (6, "A"), (0, "B")])
def test_an_uneven_split_reports_the_worse_feed(split_a, lost):
    r = evaluate("feed", shelves=6, split_a=split_a)
    assert r.lost_feed == lost
    assert r.usable_watts == 33_000 * min(split_a, 6 - split_a)


@pytest.mark.parametrize(
    "kwargs",
    [dict(split_a=9), dict(split_a=-1), dict(shelves=0), dict(load_watts=0)],
)
def test_impossible_racks_are_refused(kwargs):
    with pytest.raises(ValueError):
        evaluate("none", **kwargs)


def test_the_grid_holds_every_split_and_agrees_with_evaluate():
    grid = feeds().grid
    assert len(grid) == sum(n + 1 for n in range(1, 11))
    for c in grid:
        assert [r.failure for r in c.results] == list(FAILURES)
        for r in c.results:
            assert r == evaluate(r.failure, shelves=c.shelves, split_a=c.split_a)


def test_route():
    body = client.get("/api/feeds?shelves=6&split_a=3&failure=feed").json()
    assert body["result"]["usableWatts"] == 99_000
    assert body["result"]["shortfallWatts"] == 21_000
    assert [m["shelves"] for m in body["minimums"]] == [4, 4, 5, 8]
    default = client.get("/api/feeds").json()
    assert (default["shelves"], default["splitA"]) == (8, 4)
    assert client.get("/api/feeds?shelves=4&split_a=5").status_code == 422
    assert client.get("/api/feeds?failure=busbar").status_code == 422


def test_the_catalog_quotes_the_computed_derate():
    for level in (1, 3, 5):
        text = str(client.get(f"/api/catalog?level={level}").json())
        assert "132 k" in text and "99 k" in text and "82.5" in text


def test_the_feed_arithmetic_is_pure():
    assert_engine_is_pure(app.feeds)
