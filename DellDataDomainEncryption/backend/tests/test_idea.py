"""Data Domain encryption's one idea: turning it on locks what comes in, and what is there stays open."""

import pytest

from app.engine import ACT_PHASE, WHAT_IF, cleaned, key_replaced, new_key, simulate, switched_on
from app.facts import DELL_EXAMPLE_PER_DAY, RENEWED, STORE


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _look(label, block):
    return next(k for k in _act()[label].looks if k.region_id == block)


def test_the_store_holds_100_terabytes_on_every_step():
    assert all(s.ledger.total == STORE == 100 for s in _act().values())
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[100, 0, 0], [90, 10, 0], [0, 100, 0], [0, 90, 10], [0, 90, 10]]


def test_the_screen_says_on_while_nine_tenths_lie_open():
    assert _look("The screen says on", "display").text == "on"
    assert _look("The screen says on", "thief").text == "90 TB"


@pytest.mark.parametrize("renewed", [5, 10, 20])
def test_without_the_command_the_open_part_shrinks_only_by_what_is_replaced(renewed):
    open_ = [switched_on(m, renewed)[0] for m in range(0, 24)]
    assert open_[0] == STORE and all(a - b == (renewed if a else 0) for a, b in zip(open_, open_[1:]))


def test_it_takes_ten_months_to_wait():
    assert switched_on(9)[0] == RENEWED and switched_on(10)[0] == 0


def test_the_first_key_stays_as_long_as_data_hang_on_it():
    rotated = new_key(cleaned(switched_on(1)), 1)
    assert rotated[1] == 90
    assert _look("A new key for what is new", "keys").text == "2 keys"
    assert key_replaced(rotated) == (0, 0, 100)


def test_the_lost_word_shuts_out_the_owner_and_moves_no_data():
    a, b = _act()["A new key for what is new"], _act()["Locked for the move, and the word is lost"]
    assert a.ledger.rows == b.ledger.rows
    assert _look(b.label, "owner").text == _look(b.label, "thief").text == "nothing"


def test_the_16_hours_follow_from_dells_example():
    assert round(STORE / DELL_EXAMPLE_PER_DAY * 24) == 16


def test_only_a_second_cleaning_frees_the_first_key():
    for c in WHAT_IF.cells:
        if "can be deleted" in c.headline:
            assert c.ledger.rows[1].value == 0 and c.key.endswith("-3")
