"""The R6525's one idea: borders move, channels do not."""

import pytest

from app.engine import ACT_PHASE, ALL_CHANNELS, channels_per_node, node_bandwidth, simulate
from app.machine import C
from twinkit.poweredge import poweron_seconds


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_there_are_always_sixteen_channels():
    assert {s.ledger.total for s in _act().values()} == {ALL_CHANNELS} == {16}


@pytest.mark.parametrize("label, nps", [("One neighbourhood each", 1), ("Two halves", 2), ("Four quarters", 4)])
def test_the_rows_are_the_nodes(label, nps):
    rows = _act()[label].ledger.rows
    assert len(rows) == C.sockets * nps
    assert {r.value for r in rows} == {channels_per_node(nps)}


def test_total_bandwidth_is_the_same_at_every_setting():
    assert {round(node_bandwidth(n) * n * C.sockets, 1) for n in (1, 2, 4)} == {409.6}


def test_each_change_costs_one_whole_power_on():
    t = {s.label: s.elapsed_seconds for s in simulate()}
    assert t["Two halves"] - t["One neighbourhood each"] == poweron_seconds(C) == t["Four quarters"] - t["Two halves"]
