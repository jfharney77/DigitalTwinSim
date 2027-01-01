"""The one idea: partitions share out what a server sends, and have no say in what it is sent."""

import pytest

from app.engine import ALL_GREEDY, CARDS, IN, OPEN_TOP, ORDINARY, OUT, UNDIVIDED, WHAT_IF, settings, simulate, traffic
from app.facts import PORT_GBPS


def _rows(label):
    return [r.value for s in simulate() if s.label == label for r in s.ledger.rows]


def test_the_cable_is_the_total_on_every_step():
    assert all(s.ledger.total == PORT_GBPS for s in simulate() if s.ledger)


def test_the_figures_of_the_story():
    assert _rows("Undivided, and a guest moves away") == [9, 1, 0]
    assert _rows("Four lanes, and nobody may pass 25%") == [2.5, 3, 4.5]
    assert _rows("A quarter for sure, and no upper limit") == [7, 3, 0]
    assert _rows("All four want everything") == [2.5, 7.5, 0]


def test_a_guest_that_comes_in_finds_the_port_as_if_it_were_undivided():
    assert _rows("The same rules, and a guest comes in") == _rows("Undivided, and a guest moves away")


def test_no_setting_on_the_card_changes_anything_that_comes_in():
    for limit in (100, 70, 50, 25):
        assert len({tuple(traffic(IN, card, ORDINARY, limit)) for _, card in CARDS}) == 1


def test_no_limit_at_the_switch_changes_anything_that_goes_out():
    for _, card in CARDS:
        assert len({tuple(traffic(OUT, card, ORDINARY, limit)) for limit in (100, 70, 50, 25)}) == 1


def test_guaranteed_shares_have_to_make_a_hundred():
    assert settings((97, 1, 1, 1), (100,) * 4)
    for wrong in ((25, 25, 25, 20), (100, 0, 0, 0), (30, 30, 30, 30)):
        with pytest.raises(ValueError):
            settings(wrong, (100,) * 4)


def test_a_guaranteed_share_is_kept_however_much_the_others_want():
    shares = OPEN_TOP[0]
    assert all(got >= PORT_GBPS * share / 100 for got, share in zip(traffic(OUT, OPEN_TOP, ALL_GREEDY), shares))


def test_without_the_cable_all_four_partitions_are_gone():
    for card in (UNDIVIDED, OPEN_TOP):
        assert traffic(OUT, card, ORDINARY, capacity=0) == [0, 0, 0, 0]


def test_the_disks_are_short_only_where_nothing_holds_the_move_back():
    short = {c.key for c in WHAT_IF.cells if c.tone == "warn"}
    assert short == {f"2-{card}-0" for card in range(4)} | {f"{what}-0-{limit}" for what in (0, 1) for limit in range(4)}
