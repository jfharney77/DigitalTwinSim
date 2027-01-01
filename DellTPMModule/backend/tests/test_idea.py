"""The TPM module's one idea: it can't tell its owner's repair from a theft, so the owner needs the key."""

from itertools import product

from app.engine import ACT_PHASE, WHAT_IF, card_works, count, outcome, simulate
from app.facts import DIGITS_IN_A_GROUP, KEY_GROUPS, KEYS_SAVED, MINUTES_A_KEY, SERVERS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _look(label, region):
    return next(k for k in _act()[label].looks if k.region_id == region)


def test_there_are_twelve_servers_on_every_step():
    assert all(s.ledger.total == SERVERS == 12 for s in _act().values())


def test_the_steps_say_what_the_spec_says():
    assert [_rows(k) for k in _act()] == [[12, 0, 0], [12, 0, 0], [11, 1, 0], [12, 0, 0], [11, 0, 1]]


def test_a_card_that_was_taken_out_works_on_no_board():
    assert not any(card_works(pulled_out=True, same_board=b) for b in (True, False))
    assert card_works(pulled_out=False, same_board=True) and not card_works(pulled_out=False, same_board=False)


def test_after_a_change_of_board_no_sealed_server_starts_by_itself():
    assert {outcome(sealed=True, same_card=False, key_saved=k) for k in (True, False)} == {"asks", "anew"}


def test_only_the_note_decides_whether_a_server_can_be_saved():
    for sealed, same, key in product((True, False), repeat=3):
        if outcome(sealed, same, key) == "anew":
            assert not key
    assert all(c.ledger.rows[2].value == 0 for c in WHAT_IF.cells if c.key.endswith("-4")), "twelve keys in the safe lose nothing"
    assert any(c.ledger.rows[2].value == 1 for c in WHAT_IF.cells if c.key.endswith("-3")), "eleven can still lose one"


def test_the_server_of_the_story_stands_where_its_key_does():
    def place(label, tone):
        n = 0
        for run in _look(label, "fleet").cells:
            if run.tone == tone:
                return n
            n += run.count
    assert place("A board breaks, and a new one goes in", "second") < KEYS_SAVED <= place("A board breaks in one of the other four", "warn")


def test_the_key_has_96_digits_and_twelve_keys_take_twelve_minutes():
    assert KEY_GROUPS * DIGITS_IN_A_GROUP == 96 and SERVERS * MINUTES_A_KEY == 12 and count(1, 0) == (11, 1, 0)


def test_the_disks_are_whole_on_every_step():
    assert all(_look(label, "disks").text == "whole" for label in _act())
