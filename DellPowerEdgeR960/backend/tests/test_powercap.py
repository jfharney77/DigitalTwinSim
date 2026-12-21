"""The power cap across four sockets (DCI-253): ``app/powercap.py``.

The model's algebra is tested in ``twinkit/tests/test_dvfs.py``. Here: the
R960's constants, both tables as the spec printed them, the properties the
spec asks for, the served answer, and that the placement trace did not move.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import engine, powercap
from app.main import app
from app.powercap import (
    FLOOR_W, FULL_W, GRID_CAPS, LAW, LOADS, POLICIES, WORK, WORKLOADS, split, state,
)

client = TestClient(app)


# --- Constants --------------------------------------------------------------


def test_a_socket_draws_350_w_at_full_clock_and_116_at_the_floor():
    assert LAW.full_watts == 350.0
    assert LAW.floor_watts == pytest.approx(116.0)
    assert FULL_W == 1400.0
    assert FLOOR_W == pytest.approx(464.0)


def test_the_interleaved_memory_term_is_the_traces_own_latency_ratio():
    trace = engine.simulate()
    inter = next(s for s in trace if s.phase == "interleaved").latency_multiple
    aware = next(s for s in trace if s.phase == "numa-aware").latency_multiple
    assert (inter, aware) == (1.525, 1.07)
    assert powercap.latency_ratio() == pytest.approx(inter / aware)
    assert powercap.MEMORY_SHARE_INTERLEAVED == pytest.approx(0.55 * 1.525 / 1.07)
    assert WORK["interleaved"].time(1.0) == pytest.approx(1.234, abs=5e-4)
    assert WORK["numa-aware"].rate(1.0) == pytest.approx(1.0)


def test_the_hot_shard_is_on_the_socket_the_trace_takes_offline():
    assert powercap.HOT_SOCKET == engine.OFFLINE_SOCKET == 4
    assert LOADS["hot-shard"] == (1.0, 1.0, 1.0, 2.0)


# --- The spec's tables (to 0.001) --------------------------------------------

#: cap, clock, NUMA-aware rate, interleaved rate as a share of its own full clock
SPEC_EVEN = [
    (1400, 1.000, 1.000, 1.000),
    (1200, 0.928, 0.966, 0.973),
    (1000, 0.843, 0.923, 0.937),
    (800, 0.737, 0.862, 0.885),
    (700, 0.669, 0.818, 0.847),
]

#: cap, even service, by-load service, watts used by load, gain %.
#: Two cells differ from the spec in the third decimal; see below.
SPEC_HOT = [
    (1400, 0.500, 0.500, 698, 0.0),
    (1200, 0.483, 0.500, 698, 3.5),
    (1000, 0.4615, 0.500, 698, 8.4),
    (800, 0.431, 0.500, 698, 16.1),
    (700, 0.409, 0.500, 698, 22.2),
    (600, 0.379, 0.4625, 600, 22.0),
]


def test_the_even_load_table():
    rows = powercap.even_table()
    assert [r.cap_watts for r in rows] == [c for c, *_ in SPEC_EVEN]
    for row, (_, clock, aware, inter) in zip(rows, SPEC_EVEN):
        assert row.clock_fraction == pytest.approx(clock, abs=1e-3)
        assert row.aware_rate == pytest.approx(aware, abs=1e-3)
        assert row.interleaved_of_own_full == pytest.approx(inter, abs=1e-3)


def test_the_hot_shard_table():
    rows = powercap.hot_table()
    assert [r.cap_watts for r in rows] == [c for c, *_ in SPEC_HOT]
    for row, (_, even, best, used, gain) in zip(rows, SPEC_HOT):
        assert row.even_service == pytest.approx(even, abs=1e-3)
        assert row.by_load_service == pytest.approx(best, abs=1e-3)
        assert row.by_load_watts_used == pytest.approx(used, abs=0.1)
        assert row.gain_percent == pytest.approx(gain, abs=0.05)
    assert rows[0].by_load_watts == [116.0, 116.0, 116.0, 350.0]
    assert rows[-1].by_load_watts == [116.0, 116.0, 116.0, 252.0]


def test_two_cells_the_spec_rounded_twice():
    """The spec printed 0.462 (even cap, 1,000 W) and 0.463 (by load, 600 W).
    The values are 0.46145 and 0.46246: 0.461 and 0.462 to three places. The
    spec rounded the four-place figures 0.4615 and 0.4625 a second time."""
    even = split(1000, "even", "hot-shard", "numa-aware").service
    best = split(600, "by-load", "hot-shard", "numa-aware").service
    assert even == pytest.approx(0.461453, abs=1e-6)
    assert best == pytest.approx(0.462456, abs=1e-6)
    assert (round(even, 3), round(best, 3)) == (0.461, 0.462)
    assert (round(round(even, 4), 3), round(round(best, 4) + 1e-9, 3)) == (0.462, 0.463)


def test_the_headline_percentages():
    def loss(cap, placement):
        s = split(cap, "even", "even", placement)
        return 100 * (1 - s.service / powercap.uncapped_service("even", placement))

    assert loss(1000, "numa-aware") == pytest.approx(7.7, abs=0.05)
    assert loss(1000, "interleaved") == pytest.approx(6.3, abs=0.05)
    assert loss(700, "numa-aware") == pytest.approx(18.2, abs=0.05)
    assert loss(700, "interleaved") == pytest.approx(15.3, abs=0.05)
    # NUMA-aware is faster in absolute terms at every cap.
    aware = split(1000, "even", "even", "numa-aware").service
    inter = split(1000, "even", "even", "interleaved").service
    assert (round(aware, 3), round(inter, 3)) == (0.923, 0.759)
    for cap in GRID_CAPS:
        assert (split(cap, "even", "even", "numa-aware").service
                > split(cap, "even", "even", "interleaved").service)


def test_by_load_holds_full_service_to_698_w_and_saves_702_at_no_cap():
    assert powercap.hold_watts() == pytest.approx(698.0)
    s = state(1400, "by-load", "hot-shard", "numa-aware")
    assert (s.service_level, s.watts_used, s.watts_unused) == (0.5, 698.0, 702.0)
    assert split(698, "by-load", "hot-shard", "numa-aware").service == pytest.approx(0.5)
    assert split(697, "by-load", "hot-shard", "numa-aware").service < 0.5


# --- The properties the spec asks for -----------------------------------------


def test_equal_split_is_optimal_for_identical_loads():
    """Move watts between any two sockets and both the total and the slowest
    socket get worse, for either placement."""
    for placement in ("numa-aware", "interleaved"):
        work = WORK[placement]
        for cap in (600, 800, 1000, 1200):
            each = cap / 4
            base = work.rate(LAW.clock_for_watts(each))
            for delta in (0.5, 5.0, 25.0):
                if each - delta < LAW.floor_watts or each + delta > LAW.full_watts:
                    continue
                up = work.rate(LAW.clock_for_watts(each + delta))
                down = work.rate(LAW.clock_for_watts(each - delta))
                assert up + down < 2 * base
                assert down < base
            # and the search finds nothing better than the equal split
            assert split(cap, "by-load", "even", placement).service == pytest.approx(
                split(cap, "even", "even", placement).service, abs=1e-9)


def test_service_never_falls_as_the_cap_rises():
    for load, placement in WORKLOADS:
        for policy in POLICIES:
            levels = [split(c, policy, load, placement).service for c in range(464, 1500, 2)]
            assert all(b >= a - 1e-12 for a, b in zip(levels, levels[1:])), (load, policy)


def test_by_load_is_never_below_even():
    for load, placement in WORKLOADS:
        for cap in range(464, 1500, 2):
            assert (split(cap, "by-load", load, placement).service
                    >= split(cap, "even", load, placement).service - 1e-9)


def test_no_split_spends_more_than_the_cap_or_leaves_the_clock_range():
    for load, placement in WORKLOADS:
        for policy in POLICIES:
            for cap in range(464, 1500, 2):
                s = split(cap, policy, load, placement)
                assert s.watts_used <= cap + 1e-6
                assert all(0.4 - 1e-12 <= x <= 1.0 for x in s.clocks)


def test_below_four_floors_there_is_no_answer():
    assert split(463, "even", "even", "numa-aware") is None
    with pytest.raises(ValueError):
        state(463, "by-load", "hot-shard", "numa-aware")
    with pytest.raises(ValueError):
        split(1000, "even", "hot-shard", "interleaved")
    with pytest.raises(ValueError):
        split(1000, "greedy", "even", "numa-aware")


# --- Sensitivity --------------------------------------------------------------


def test_the_sweep_at_this_twins_constants_is_the_table_row():
    s = powercap.sensitivity()
    here = next(r for r in s.rows if r.dynamic_to_static == 2.5)
    assert here.clock_fraction == pytest.approx(0.8434, abs=1e-4)
    assert here.cost_percent == pytest.approx(7.7, abs=0.05)
    assert s.cut_percent == pytest.approx(28.6, abs=0.05)


def test_where_the_cost_crosses_five_percent_and_that_it_never_reaches_fifteen():
    s = powercap.sensitivity()
    assert [r.compute_share_at_five_percent for r in s.rows] == [
        0.219, 0.257, 0.284, 0.304, 0.319, 0.332]
    assert all(r.compute_share_at_fifteen_percent is None for r in s.rows)
    worst = max(powercap.cut_cost(a / 100, r)[1]
                for a in range(20, 71) for r in powercap.SWEEP_RATIOS)
    best = min(powercap.cut_cost(a / 100, r)[1]
               for a in range(20, 71) for r in powercap.SWEEP_RATIOS)
    assert (round(100 * best, 1), round(100 * worst, 1)) == (3.1, 14.4)


def test_the_closed_form_crossing_is_the_cost_it_names():
    for ratio in powercap.SWEEP_RATIOS:
        x, _ = powercap.cut_cost(0.45, ratio)
        for target in (0.05, 0.15):
            a = powercap.compute_share_for_cost(target, x)
            if 0 < a < 1:
                assert powercap.cut_cost(a, ratio)[1] == pytest.approx(target, abs=1e-12)


def test_cost_rises_with_the_compute_share_and_falls_with_the_dynamic_share():
    for ratio in powercap.SWEEP_RATIOS:
        costs = [powercap.cut_cost(a / 100, ratio)[1] for a in range(20, 71)]
        assert all(b > a for a, b in zip(costs, costs[1:]))
    for a in (0.2, 0.45, 0.7):
        costs = [powercap.cut_cost(a, r)[1] for r in powercap.SWEEP_RATIOS]
        assert all(b < a_ for a_, b in zip(costs, costs[1:]))


# --- The served answer --------------------------------------------------------


def test_the_route_serves_six_steps_in_the_specs_order():
    body = client.get("/api/cap").json()
    assert [(s["capWatts"], s["policy"], s["load"]) for s in body["steps"]] == [
        (1400, "even", "even"), (1000, "even", "even"), (1000, "even", "hot-shard"),
        (1000, "by-load", "hot-shard"), (700, "even", "hot-shard"), (700, "by-load", "hot-shard"),
    ]
    assert [s["serviceLevel"] for s in body["steps"]] == [1.0, 0.9229, 0.4615, 0.5, 0.4091, 0.5]
    assert all(s["label"] and s["description"] for s in body["steps"])
    assert (body["fullWatts"], body["floorWatts"], body["holdWatts"]) == (1400, 464.0, 698.0)


def test_every_assumption_is_listed_and_tagged():
    body = client.get("/api/cap").json()
    by = {a["symbol"]: a for a in body["assumptions"]}
    assert set(by) == {"P_s", "D", "x_min", "a", "m", "m'", "L_4"}
    assert {s: by[s]["value"] for s in ("P_s", "D", "x_min", "a", "m")} == {
        "P_s": 100.0, "D": 250.0, "x_min": 0.4, "a": 0.45, "m": 0.55}
    assert all(a["tag"] in ("estimate", "twin") and a["note"] for a in by.values())
    assert by["m'"]["tag"] == "twin" and by["m'"]["value"] == 0.784
    assert all(by[s]["tag"] == "estimate" for s in ("P_s", "D", "x_min", "a", "m", "L_4"))


def test_the_grid_covers_every_workload_policy_and_cap_once():
    body = client.get("/api/cap").json()
    keys = [(g["load"], g["placement"], g["policy"], g["capWatts"]) for g in body["grid"]]
    assert len(keys) == len(set(keys)) == len(WORKLOADS) * len(POLICIES) * len(GRID_CAPS)
    for g in body["grid"]:
        assert g["wattsUsed"] + g["wattsUnused"] == pytest.approx(g["capWatts"], abs=0.11)
        assert g["serviceLevel"] == pytest.approx(min(s["service"] for s in g["sockets"]), abs=1e-4)
        assert len(g["sockets"]) == 4 and g["label"] == ""


def test_a_grid_row_at_a_worked_step_equals_the_step():
    body = client.get("/api/cap").json()
    index = {(g["load"], g["placement"], g["policy"], g["capWatts"]): g for g in body["grid"]}
    for step in body["steps"]:
        row = index[(step["load"], step["placement"], step["policy"], step["capWatts"])]
        for key in ("sockets", "serviceLevel", "serviceOfUncapped", "wattsUsed", "wattsUnused",
                    "byLoadGainPercent"):
            assert row[key] == step[key]


def test_numbers_do_not_change_with_the_reading_level():
    def strip(body):
        for s in body["steps"]:
            s.pop("description"); s.pop("label")
        body.pop("intro"); body.pop("introTitle")
        return body

    base = strip(client.get("/api/cap?level=3").json())
    for level in (1, 2, 4, 5):
        assert strip(client.get(f"/api/cap?level={level}").json()) == base


def test_every_level_of_every_step_quotes_its_own_service_level():
    for level in (1, 2, 3, 4, 5):
        body = client.get(f"/api/cap?level={level}").json()
        for s in body["steps"][2:]:
            exact = split(s["capWatts"], s["policy"], s["load"], s["placement"]).service
            quoted = f"{round(exact, 3):g}"
            assert quoted in s["description"], (level, s["label"], quoted)
        assert "estimate" in body["intro"].lower()


def test_the_copy_does_not_call_the_split_a_dell_feature():
    body = client.get("/api/cap").json()
    text = " ".join([body["intro"], *body["caveats"], *(s["description"] for s in body["steps"])])
    assert "policy question" in text
    assert not re.search(r"Dell (says|states|publishes a|rates)|Intel (says|states|rates)", text)
    assert any("Dell and Intel publish no" in c for c in body["caveats"])


def test_the_placement_trace_still_states_no_wattage():
    """The cap lives on its own route. The trace is the same ten steps."""
    trace = client.get("/api/placement").json()["trace"]
    assert len(trace) == 10
    for s in trace:
        assert not re.search(r"\d\s?(W|kW|watts)\b", s["description"]), s["step"]
        assert "capWatts" not in s


def test_the_module_is_pure():
    tree = ast.parse(Path(powercap.__file__).read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(("." * node.level) + (node.module or ""))
    assert imported <= {"__future__", "twinkit", ".", ".leveling", ".models"}, imported


def test_the_served_gain_is_the_tables_gain_and_never_negative():
    body = client.get("/api/cap").json()
    table = {r["capWatts"]: r["gainPercent"] for r in body["hotTable"]}
    for g in body["grid"]:
        assert g["byLoadGainPercent"] >= 0
        if g["load"] == "hot-shard" and g["capWatts"] in table:
            assert g["byLoadGainPercent"] == table[g["capWatts"]]
        if g["load"] == "even":
            assert g["byLoadGainPercent"] == 0
