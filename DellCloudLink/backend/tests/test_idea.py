"""CloudLink's one idea: the key goes to a call from the right place, and to nobody else without a person."""

from itertools import product

from app.engine import ACT_PHASE, IMPOSSIBLE, RUNNING, WAITING, WHAT_IF, Start, lodge_comes_back, outcome, simulate
from app.facts import STARTS


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_every_step_has_a_hundred_starts():
    assert all(sum(v) == STARTS for v in _rows().values())


def test_the_steps():
    assert list(_rows().values()) == [[100, 0, 0], [99, 0, 1], [99, 1, 0], [95, 5, 0], [100, 0, 0], [0, 0, 100]]


def test_no_key_leaves_for_an_unapproved_address_without_a_yes():
    for reaches, original in product((True, False), repeat=2):
        assert outcome(Start(reaches=reaches, approved=False, original=original)) != RUNNING
    assert outcome(Start(approved=False, accepted=True)) == RUNNING


def test_a_copy_that_cannot_call_never_runs():
    for approved, original, accepted in product((True, False), repeat=3):
        assert outcome(Start(False, approved, original, accepted)) == IMPOSSIBLE


def test_a_copy_inside_the_fence_waits():
    assert outcome(Start(original=False)) == WAITING


def test_a_lodge_on_its_own_storage_is_never_called_safe():
    assert not lodge_comes_back(on_own_storage=True) and lodge_comes_back(on_own_storage=True, spare_outside=True)
    inside = [c for c in WHAT_IF.cells if c.key.endswith("-1")]
    assert len(inside) == 10 and all(c.tone == "warn" and c.ledger.rows[2].value == STARTS and "not safe" in c.headline for c in inside)
