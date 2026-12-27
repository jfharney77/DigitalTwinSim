"""DCI-314: how fast the live rebalance may copy under the service floor.

The model is pace.py's closed form. These tests check it three ways: against
an independent numeric solve of the same two equations, against the catalog
item's table (stated at 4:1 reduction), and against the table the page shows
(5:1, Dell's guarantee for the generation before Elite, read 2026-12-19).
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

import app.pace as pace_module
from app.engine import SERVICE_FLOOR_PCT, simulate
from app.main import app as api
from app.pace import (
    ARRAY_CAPACITY_IOPS,
    BASE_IOPS_THOUSANDS,
    CAP_PCT,
    COPY_COST_IOPS_PER_MB_S,
    ESTATE_EFFECTIVE_TB,
    PACE,
    PRIOR_REDUCTION,
    ROWS,
    SPEC_REDUCTION,
    WINDOW_S,
    copy_hours,
    copy_rate_mb_s,
    max_copy_share,
    served_iops,
    served_share,
    window_check,
    window_needs_share,
)
from twinkit.testing import assert_engine_is_pure
from twinkit.units import parse


def test_pace_module_is_pure():
    assert_engine_is_pure(pace_module)


def test_the_floor_is_a_fifteen_percent_cap():
    assert max_copy_share(85) == pytest.approx(0.15)
    assert max_copy_share(SERVICE_FLOOR_PCT) == pytest.approx(0.15)
    assert CAP_PCT == 15
    assert served_share(max_copy_share(85)) == pytest.approx(0.85)


@pytest.mark.parametrize("q", range(1, 257))
def test_the_served_share_does_not_depend_on_queue_depth(q):
    """X / X0 = 1 - u for every Q from 1 to 256, at the cap and below it."""
    for u in (0.02, 0.08, 0.15):
        c = copy_rate_mb_s(u)
        x0 = served_iops(q, ARRAY_CAPACITY_IOPS, COPY_COST_IOPS_PER_MB_S, 0.0)
        x = served_iops(q, ARRAY_CAPACITY_IOPS, COPY_COST_IOPS_PER_MB_S, c)
        assert x / x0 == pytest.approx(1.0 - u, rel=1e-12)


def _solve_numerically(q: float, mu: float, taken: float) -> float:
    """The same model without the closed form: find X with X = q / R and
    R = 1 / (mu - taken - X), by bisection on X."""
    left = mu - taken
    lo, hi = 0.0, left
    for _ in range(200):
        mid = (lo + hi) / 2.0
        response = 1.0 / (left - mid)
        if q / response > mid:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


@pytest.mark.parametrize("q", [1, 2, 8, 32, 64, 256])
@pytest.mark.parametrize("u", [0.0, 0.02, 0.08, 0.15])
def test_the_closed_form_is_the_solution_of_the_two_equations(q, u):
    c = copy_rate_mb_s(u)
    closed = served_iops(q, ARRAY_CAPACITY_IOPS, COPY_COST_IOPS_PER_MB_S, c)
    solved = _solve_numerically(q, ARRAY_CAPACITY_IOPS, COPY_COST_IOPS_PER_MB_S * c)
    assert closed == pytest.approx(solved, rel=1e-9)


def test_the_units_close():
    """u is a pure number, and bytes over a rate is a time."""
    iops, mb_s = parse("IOPS"), parse("MB/s")
    cost = iops / mb_s
    assert (cost * mb_s / iops).dimensionless
    seconds = parse("TB") / mb_s
    assert seconds.same_dims(parse("s"))
    # 1 TB at 1 MB/s is 10^6 seconds: the MB_PER_TB the module multiplies by.
    assert seconds.scale == pytest.approx(pace_module.MB_PER_TB)


# The catalog item's table, stated with 4:1 reduction: share, host kIOPS,
# MB/s, hours for 300 TB (reduced) and for 1,200 TB (unreduced).
SPEC_TABLE = [
    (2, 245.0, 250, 333, 1333),
    (8, 230.0, 1000, 83, 333),
    (15, 212.5, 1875, 44, 178),
]


@pytest.mark.parametrize("share,host,rate,h300,h1200", SPEC_TABLE)
def test_the_catalog_items_table_at_four_to_one(share, host, rate, h300, h1200):
    u = share / 100
    assert ESTATE_EFFECTIVE_TB / SPEC_REDUCTION == 300
    assert BASE_IOPS_THOUSANDS * served_share(u) == pytest.approx(host)
    assert copy_rate_mb_s(u) == pytest.approx(rate)
    assert round(copy_hours(ESTATE_EFFECTIVE_TB, SPEC_REDUCTION, u)) == h300
    assert round(copy_hours(ESTATE_EFFECTIVE_TB, 1.0, u)) == h1200


def test_the_catalog_items_window_check_at_four_to_one():
    need, fits = window_check(ESTATE_EFFECTIVE_TB, SPEC_REDUCTION, WINDOW_S)
    # 300 TB in 20,880 s is 14,368 MB/s: 115 % of the array.
    assert 300e6 / WINDOW_S == pytest.approx(14367.8, abs=0.1)
    assert round(100 * need) == 115
    assert fits is False


# What the page shows: 5:1, the guarantee Dell's Elite launch blog gives for
# the generation before it. 1,200 / 5 = 240 TB on the wire.
SERVED_TABLE = [
    (2, 245.0, 250.0, 266.7, 1333.3),
    (8, 230.0, 1000.0, 66.7, 333.3),
    (15, 212.5, 1875.0, 35.6, 177.8),
]


@pytest.mark.parametrize("share,host,rate,reduced,unreduced", SERVED_TABLE)
def test_the_served_table_at_five_to_one(share, host, rate, reduced, unreduced):
    row = ROWS[share - 1]
    assert PRIOR_REDUCTION == 5.0
    assert row.copy_share_pct == share
    assert row.host_iops_thousands == host
    assert row.copy_rate_mb_per_s == rate
    assert row.reduced_hours == reduced
    assert row.unreduced_hours == unreduced


def test_the_rows_run_from_one_percent_to_the_cap_and_no_further():
    assert [r.copy_share_pct for r in ROWS] == list(range(1, 16))
    floor_iops = BASE_IOPS_THOUSANDS * SERVICE_FLOOR_PCT / 100
    assert all(r.host_iops_thousands >= floor_iops for r in ROWS)
    assert ROWS[-1].host_iops_thousands == floor_iops
    hours = [r.reduced_hours for r in ROWS]
    assert hours == sorted(hours, reverse=True)
    # A gentler copy keeps hosts faster and takes longer, in exact proportion.
    for r in ROWS:
        assert r.copy_rate_mb_per_s * r.reduced_hours == pytest.approx(
            ROWS[-1].copy_rate_mb_per_s * copy_hours(ESTATE_EFFECTIVE_TB, PRIOR_REDUCTION, 0.15),
            rel=2e-3,
        )


def test_the_traces_window_does_not_fit_under_its_own_floor():
    trace = simulate()
    mesh = [s for s in trace if s.phase == "mesh"][-1]
    last = [s for s in trace if s.phase == "rebalance"][-1]
    assert WINDOW_S == last.elapsed_seconds - mesh.elapsed_seconds == 20_880
    assert PACE.window_hours == 5.8
    assert PACE.reduced_tb == 240.0
    assert PACE.window_reduced.needs_rate_mb_per_s == 11494.3
    assert PACE.window_reduced.needs_share_pct == 92.0
    assert PACE.window_reduced.fits is False
    assert PACE.window_unreduced.needs_share_pct == 459.8
    assert PACE.window_unreduced.fits is False
    assert window_needs_share(ESTATE_EFFECTIVE_TB, PRIOR_REDUCTION, WINDOW_S) > 6 * max_copy_share(SERVICE_FLOOR_PCT)
    # The window would fit only for an estate about a sixth the size.
    need, fits = window_check(ESTATE_EFFECTIVE_TB / 7, PRIOR_REDUCTION, WINDOW_S)
    assert fits and need < 0.15


def test_the_figures_come_from_the_trace_not_from_typed_copies():
    trace = simulate()
    assert BASE_IOPS_THOUSANDS == trace[0].iops_thousands == 250
    assert ESTATE_EFFECTIVE_TB == trace[0].effective_tb == 1200
    assert PACE.floor_pct == SERVICE_FLOOR_PCT


def test_the_trace_is_not_changed_by_the_pace_model():
    """The trace never dips: the pace model is an estimate beside it."""
    trace = simulate()
    assert [s.iops_thousands for s in trace] == [
        250, 250, 250, 250, 250, 250, 283, 300, 760, 760, 780,
    ]
    assert math.isclose(min(s.iops_thousands for s in trace), BASE_IOPS_THOUSANDS)
    assert "never fall below the 250K baseline" in PACE.trace_note
    assert "300K" in PACE.trace_note


def test_every_constant_is_labelled_and_the_estimates_say_so():
    by_name = {c.name: c for c in PACE.constants}
    for name in ("Prior array capacity", "Cost of the copy", "Estate",
                 "Reduction of the moved data", "Service floor"):
        assert by_name[name].estimated, name
        assert by_name[name].source
    assert by_name["Prior array capacity"].source.startswith("Estimate")
    assert "5:1" in by_name["Reduction of the moved data"].source
    assert by_name["Reduction of the moved data"].url == pace_module.DELL_ELITE_BLOG
    assert by_name["How a migration moves data"].url == pace_module.DELL_CLUSTERING_PAPER
    assert not by_name["How a migration moves data"].estimated


def test_the_route_serves_it_at_every_level_with_the_same_numbers():
    client = TestClient(api)
    bodies = [client.get(f"/api/pace?level={n}").json() for n in range(1, 6)]
    for b in bodies:
        assert b["capPct"] == 15
        assert b["rows"] == bodies[2]["rows"]
        assert b["rows"][14] == {
            "copySharePct": 15, "hostIopsThousands": 212.5, "hostSharePct": 85.0,
            "copyRateMbPerS": 1875.0, "reducedHours": 35.6, "unreducedHours": 177.8,
        }
        assert b["windowReduced"]["fits"] is False
    assert client.get("/api/pace").json() == bodies[2]
    assert len({b["intro"] for b in bodies}) == 5
    assert len({b["verdict"] for b in bodies}) == 5
    assert len(bodies[0]["intro"]) > len(bodies[4]["intro"])
    assert "35.6 hours" in bodies[2]["verdict"]
    assert "92%" in bodies[2]["verdict"]


def test_the_join_route_carries_no_pace_field():
    body = TestClient(api).get("/api/join").json()
    assert set(body) == {"trace", "viz"}
