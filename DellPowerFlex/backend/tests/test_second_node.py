"""``scenario=second-node``: two node losses in turn, at two fill levels."""

from __future__ import annotations

from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import capacity, secondnode
from app.engine import simulate
from app.main import app as api
from app.secondnode import capacity_for, simulate_second_node

FILLS = capacity.FILLS


@pytest.mark.parametrize("fill, final", [(70, 100), (90, 78)])
def test_where_each_fill_ends(fill, final):
    assert simulate_second_node(fill)[-1].protected_percent == final


@pytest.mark.parametrize("fill", FILLS)
def test_io_never_stops_and_no_data_is_lost(fill):
    trace = simulate_second_node(fill)
    first_io = next(i for i, s in enumerate(trace) if s.iops_thousands)
    assert trace[first_io].phase == "io"
    assert all(s.iops_thousands > 0 for s in trace[first_io:])
    # Every chunk keeps at least one copy: the data always fits what is online.
    for s in trace[first_io:]:
        assert capacity.data_stored(fill) <= s.nodes_online
        assert "lost data" not in s.label.lower()


@pytest.mark.parametrize("fill", FILLS)
def test_the_first_loss_rebuilds_in_full_and_spends_the_spare(fill):
    trace = simulate_second_node(fill)
    assert trace[7].phase == "rebalanced"
    assert trace[7].protected_percent == 100
    assert trace[7].spare_nodes_free == 0
    assert trace[5].spare_nodes_free == 1


@pytest.mark.parametrize("fill", FILLS)
def test_the_second_rebuild_uses_all_four(fill):
    s = simulate_second_node(fill)[9]
    assert s.phase == "rebuild"
    assert s.rebuild_participants == s.nodes_online == 4
    assert {r for r in s.active_regions if r.startswith("node-")} == {
        "node-1", "node-2", "node-3", "node-4"}


@pytest.mark.parametrize("fill", FILLS)
def test_steps_and_clock(fill):
    trace = simulate_second_node(fill)
    assert [s.step for s in trace] == list(range(11))
    times = [s.elapsed_seconds for s in trace]
    assert times == sorted(set(times))
    assert times[8] - times[7] == secondnode.WEEK_S
    assert [s.phase for s in trace] == secondnode.SCENARIOS[1].phases
    assert trace == simulate_second_node(fill)


@pytest.mark.parametrize("nodes, percent", [(6, 80), (11, 90), (100, 99)])
def test_the_threshold_is_where_the_shortfall_starts(nodes, percent):
    line = capacity.second_loss_threshold(nodes)
    assert round(100 * line) == percent
    assert capacity.shortfall(nodes - 2, 100 * line, nodes) == 0
    above = float(100 * line) + 0.01
    assert capacity.shortfall(nodes - 2, above, nodes) > 0


def test_the_arithmetic():
    assert capacity.usable_data() == Fraction(5, 2)
    assert capacity.second_loss_threshold(6) == Fraction(4, 5)
    assert capacity.shortfall(4, 90) == Fraction(1, 2)
    assert 1 - capacity.protected_after_rebuild(4, 90) == Fraction(2, 9)
    assert capacity.shortfall(5, 100) == 0  # one loss fits at any legal fill


@pytest.mark.parametrize("fill", FILLS)
def test_the_capacity_bar_adds_to_six_nodes(fill):
    cap = capacity_for(fill)
    assert [t.percent for t in cap.thresholds] == [80, 90, 99]
    for row in cap.steps:
        assert row.data + row.copies + row.spare + row.free + row.lost == pytest.approx(6, abs=0.005)
        assert min(row.data, row.copies, row.spare, row.free, row.lost, row.missing) >= 0
    assert cap.steps[-1].missing == (0.5 if fill == 90 else 0)


def test_the_default_answer_carries_nothing_new():
    client = TestClient(api)
    plain = client.get("/api/cluster").json()
    assert "capacity" not in plain
    assert all("fillPct" not in s and "spareNodesFree" not in s for s in plain["trace"])
    assert client.get("/api/cluster?scenario=node-loss&fill=70").json() == plain
    assert plain["trace"] == [s.model_dump(by_alias=True) for s in simulate()]


def test_the_scenario_route():
    client = TestClient(api)
    body = client.get("/api/cluster?scenario=second-node&fill=70").json()
    assert body["capacity"]["fillPct"] == 70
    assert body["trace"][-1]["protectedPercent"] == 100
    default_fill = client.get("/api/cluster?scenario=second-node").json()
    assert default_fill["trace"][-1]["protectedPercent"] == 78
    assert client.get("/api/cluster?scenario=nope").status_code == 404
    assert client.get("/api/cluster?scenario=second-node&fill=80").status_code == 422
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["node-loss", "second-node"]


def test_purity():
    assert_engine_is_pure(capacity)
    assert_engine_is_pure(secondnode)
