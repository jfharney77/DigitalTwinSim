"""The S160's one idea: with no memory it can trust, it says "done" only when the drives have the write."""

from itertools import product

import pytest

from app.engine import ACT_PHASE, WHAT_IF, believed, lost, places, simulate
from app.facts import UNDER_WAY, WAITING, WRITES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _told(label):
    return _act()[label].readouts[0].value


def test_a_thousand_writes_on_every_step():
    assert all(s.ledger.total == WRITES == 1000 for s in _act().values())


def test_the_steps_say_what_the_spec_says():
    assert (_rows("As delivered, \"done\" comes after the drives"), _told("As delivered, \"done\" comes after the drives")) == ([1000, 0, 0], "1,000")
    assert (_rows("The power fails"), _told("The power fails")) == ([996, 4, 0], "996")
    assert (_rows("A check makes both halves equal"), _told("A check makes both halves equal")) == ([1000, 0, 0], "996")
    assert (_rows("The power fails again"), _told("The power fails again")) == ([950, 0, 50], "1,000")


@pytest.mark.parametrize("n", [0, UNDER_WAY, WAITING, WRITES])
def test_as_delivered_it_never_believes_more_than_lies_on_both_drives(n):
    for cut, battery in product((True, False), repeat=2):
        both, one, none = places(n, early=False, cut=cut, battery_supply=battery)
        assert believed(n, early=False, cut=cut, battery_supply=battery) <= both and none == 0


def test_the_numbers_do_not_move_when_the_waiting_writes_are_lost():
    assert _rows("The power fails again") == _rows("\"Done\" is said early, for speed")
    assert [s.readouts[1].value for s in _act().values()] == ["0", "0", "0", "0", "50", "0"]


def test_with_a_battery_supply_nothing_is_lost():
    how = dict(early=True, cut=True, battery_supply=True)
    both, one, _ = places(WAITING, **how)
    assert lost(both, one, believed(WAITING, **how)) == 0 and _rows("The same cut with a battery supply") == [1000, 0, 0]


def test_nvme_drives_never_lose_a_write_that_was_called_done():
    nvme = [c for c in WHAT_IF.cells if c.key.startswith("2-")]
    assert len(nvme) == 9 and all(c.ledger.rows[2].value == 0 for c in nvme)


def test_1996_of_2000():
    both, one, _ = places(UNDER_WAY, early=False, cut=True, battery_supply=False)
    assert 2 * both + one == 1996
