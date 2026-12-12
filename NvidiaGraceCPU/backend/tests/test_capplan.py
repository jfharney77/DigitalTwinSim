"""DCI-198: cap or count. The tables are checked against an independent
script, ``tools/grace_capcount_tables.py``, which imports neither this app nor
``twinkit``."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import capplan
from app.capplan import NODE, PUE, ENERGY_PRICE, NODE_COST, SLOTS, cap_plan
from app.engine import BUDGET_WATTS, NODE_WATTS, NODES
from app.leveling import LEVELS, registry
from app.main import app
from twinkit import capcount as cc
from twinkit.testing import assert_engine_is_pure

REPO = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "grace_capcount_tables", REPO / "tools" / "grace_capcount_tables.py")
ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ref)

WATT_YEAR = ENERGY_PRICE * 8760 / 1000 * PUE
CASES = [(o, m) for o in cc.OVERLAPS for m in (0.4, 2.0)]


def rows(overlap, m, slots=SLOTS):
    return cc.plan(BUDGET_WATTS, slots, m, overlap, NODE_COST, WATT_YEAR, NODE)


def test_the_constants_are_the_twins():
    assert (NODE.static_w, NODE.dynamic_w, NODE.memory_w, NODE.rest_w) == (90, 378, 32, 100)
    # A memory-bound node at full speed is the twin's 600 W node and count.
    assert cc.node_power(3.0, 0.4, "roofline", NODE) == NODE_WATTS == 600
    assert cc.uncapped_count(rows("roofline", 0.4), NODE) == NODES == 33
    # A compute-bound one uses half the memory: 584 W, and one more fits.
    assert cc.node_power(3.0, 2.0, "roofline", NODE) == 584
    assert cc.uncapped_count(rows("roofline", 2.0), NODE) == 34


# The spec's two tables, as (N, f, node W, rack W, T, cost per unit). One
# entry differs from the spec: at 44 nodes T is 36.10, not 36.11, which came
# from the rounded frequency.
COMPUTE = [(34, 3.0, 584.0, 19856, 34.00, 8998), (36, 2.893, 555.6, 20000, 34.71, 9281),
           (40, 2.667, 500.0, 20000, 35.55, 9961), (44, 2.462, 454.5, 20000, 36.10, 10696),
           (48, 2.273, 416.7, 20000, 36.37, 11496)]
MEMORY = [(33, 3.0, 600.0, 19800, 13.20, 22562), (40, 2.587, 500.0, 20000, 16.00, 22135),
          (48, 2.163, 416.7, 20000, 19.20, 21779)]


@pytest.mark.parametrize("m,table", [(2.0, COMPUTE), (0.4, MEMORY)])
def test_the_tables_from_two_independent_implementations(m, table):
    ours = {r.nodes: r for r in rows("roofline", m)}
    for n, f, node, rack, t, cost in table:
        other = ref.row(n, m)
        for got in ((ours[n].f_ghz, ours[n].node_watts, ours[n].rack_watts,
                     ours[n].throughput, ours[n].cost_per_unit),
                    (other["f"], other["node"], other["rack"], other["t"], other["cost"])):
            assert (round(got[0], 3), round(got[1], 1), round(got[2]),
                    round(got[3], 2), round(got[4])) == (f, node, rack, t, cost)


@pytest.mark.parametrize("overlap,m", CASES)
def test_the_two_implementations_agree_at_every_count(overlap, m):
    for r in rows(overlap, m):
        other = ref.row(r.nodes, m, overlap == "additive")
        assert r.f_ghz == pytest.approx(other["f"], abs=1e-9)
        assert r.cost_per_unit == pytest.approx(other["cost"], abs=1e-6)


def test_the_headline_figures():
    compute, memory = cap_plan("roofline", 2.0), cap_plan("roofline", 0.4)
    assert (compute.throughput_gain_pct, compute.cost_change_pct) == (7.0, 27.8)
    assert (compute.break_even_kind, compute.break_even_node_cost) == ("below", 183)
    assert compute.energy_optimal_ghz == 2.19
    assert (memory.throughput_gain_pct, memory.cost_change_pct) == (45.5, -3.5)
    assert memory.break_even_kind == "always"
    assert memory.low_clock.rack_watts == 10579
    assert memory.low_clock.throughput_loss_pct == 0
    assert memory.low_clock.saving_per_year == 15751
    additive = cap_plan("additive", 0.4)
    assert (additive.throughput_gain_pct, additive.cost_change_pct) == (32.3, 6.3)
    assert (additive.break_even_kind, additive.break_even_node_cost) == ("below", 2285)


def test_the_verdict_flips_with_the_overlap_model():
    assert "cap and add nodes" in cap_plan("roofline", 0.4).verdict
    assert "run fewer nodes at full speed" in cap_plan("additive", 0.4).verdict


@pytest.mark.parametrize("overlap,m", CASES)
def test_the_break_even_is_where_the_two_costs_meet(overlap, m):
    plan_rows = rows(overlap, m)
    base = plan_rows[cc.uncapped_count(plan_rows, NODE) - 1]
    top = cc.best_row(plan_rows)
    kind, price = cc.break_even_node_cost(base, top, WATT_YEAR)
    if price is None:
        return
    at = lambda r, c: (r.nodes * c + WATT_YEAR * r.rack_watts) / r.throughput
    assert at(base, price) == pytest.approx(at(top, price))
    assert at(top, price * 0.9) < at(base, price * 0.9)
    assert at(top, price * 1.1) > at(base, price * 1.1)


@pytest.mark.parametrize("overlap,m", CASES)
def test_the_staircase(overlap, m):
    plan_rows = rows(overlap, m)
    f = [r.f_ghz for r in plan_rows]
    assert f == sorted(f, reverse=True)
    # Monotone in N up to the 48 slots.
    t = [r.throughput for r in plan_rows]
    assert t == sorted(t)
    for r in plan_rows:
        assert r.rack_watts <= BUDGET_WATTS
        assert r.cores_watts + r.memory_watts + r.rest_watts == pytest.approx(r.node_watts)
        # A corner: the ceiling, or the budget used up.
        assert r.f_ghz == 3.0 or r.rack_watts == pytest.approx(BUDGET_WATTS)
        if r.f_ghz < 3.0:
            over = r.nodes * cc.node_power(r.f_ghz + 1e-6, m, overlap, NODE)
            assert over > BUDGET_WATTS


def test_beyond_the_energy_optimal_clock_more_nodes_do_less_work():
    """With the budget binding, T = budget x X / P, so T peaks where energy per
    unit is least. 48 slots are just short of that for compute-bound work."""
    plan_rows = rows("roofline", 2.0, slots=62)
    top = cc.best_row(plan_rows)
    assert top.nodes == 50 and plan_rows[-1].nodes == 62
    assert plan_rows[-1].throughput < top.throughput
    assert top.f_ghz == pytest.approx(cc.energy_optimal_f(2.0, "roofline", NODE), abs=0.03)
    assert cap_plan("roofline", 2.0, slots=62).filled.nodes == 50


def test_memory_bound_flatness_and_the_additive_model_always_loses():
    fs = [1.5 + 0.05 * k for k in range(31)]
    assert {cc.node_throughput(f, 0.4, "roofline", NODE) for f in fs} == {0.4}
    for m in (0.4, 2.0):
        x = [cc.node_throughput(f, m, "additive", NODE) for f in fs]
        p = [cc.node_power(f, m, "additive", NODE) for f in fs]
        assert all(a < b for a, b in zip(x, x[1:]))
        assert all(a < b for a, b in zip(p, p[1:]))
    assert cc.energy_optimal_f(0.4, "roofline", NODE) == pytest.approx(1.5)


def test_the_same_meter_reading_reverses_the_order():
    """The 'flip' holds the code fixed, not the bandwidth reading."""
    used = cc.memory_use(3.0, 0.4, "additive", NODE)
    assert round(used, 3) == 0.714
    add, matched = cap_plan("additive", 0.4), cap_plan("roofline", 1 / used)
    assert matched.throughput_gain_pct < add.throughput_gain_pct < cap_plan(
        "roofline", 0.4).throughput_gain_pct
    assert "the order reverses" in add.same_reading
    assert cap_plan("roofline", 2.0).same_reading == ""


@pytest.mark.parametrize("overlap,m", CASES)
def test_every_verdict_names_its_model_at_every_level(overlap, m):
    client = TestClient(app)
    for level in LEVELS:
        body = client.get(f"/api/capplan?overlap={overlap}&m={m}&level={level}").json()
        assert overlap in body["verdict"]
        for row in body["rows"]:
            assert row["coresWatts"] + row["memoryWatts"] + row["restWatts"] == pytest.approx(
                row["nodeWatts"])
            assert row["rackWatts"] <= BUDGET_WATTS


def test_any_price_answers_and_prose_variants_never_conflict():
    for cost in (0, 100, 183, 700, 8000, 10**6):
        for price in (0, 0.15, 5):
            for overlap, m in CASES + [("roofline", 1.0), ("additive", 0.9)]:
                for slots in (1, 20, 34, 96):
                    cap_plan(overlap, m, cost, price, slots)
    assert registry()


def test_bad_parameters_are_refused():
    client = TestClient(app)
    for query in ("overlap=both", "m=0", "slots=0", "nodeCost=-1"):
        assert client.get(f"/api/capplan?{query}").status_code == 422


def test_the_model_is_pure():
    assert_engine_is_pure(capplan)
    assert_engine_is_pure(cc)
