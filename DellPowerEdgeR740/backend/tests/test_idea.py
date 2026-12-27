"""The R740's one idea: a boot-drive swap costs a shutdown, an open lid and a second start."""

from app.engine import ACT_PHASE, simulate
from app.machine import C
from twinkit.poweredge import poweron_seconds


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_last_row_is_the_machines_own_power_on():
    rows = {r.label: r.value for r in _act()["Mirror copied again"].ledger.rows}
    assert rows["Powering on again"] == poweron_seconds(C) > 0


def test_the_ledger_is_the_time_the_trace_spent_off():
    """Add up the durations of the steps between the failure and the running system."""
    trace = simulate()
    t = {s.label: s.elapsed_seconds for s in trace if s.phase == ACT_PHASE}
    assert t["The whole power-on again"] - t["One boot drive fails"] == _act()["Mirror copied again"].ledger.total


def test_the_ledger_never_shrinks_and_every_row_ends_above_zero():
    totals = [s.ledger.total for s in simulate() if s.phase == ACT_PHASE]
    assert totals == sorted(totals)
    assert all(r.value > 0 for r in _act()["Mirror copied again"].ledger.rows)


def test_reaching_the_part_is_the_largest_row_as_the_tour_says():
    rows = {r.label: r.value for r in _act()["Mirror copied again"].ledger.rows}
    assert max(rows, key=rows.get) == "Lid off, card out"
