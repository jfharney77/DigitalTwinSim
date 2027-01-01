"""One idea: how many cards this tower can feed is decided by the outlet."""

from app.engine import ACT_PHASE, CARDS, WHAT_IF, amps, asks, covered, from_the_wall, gives, simulate
from app.facts import FITS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _fed(label):
    return _act()[label].ledger.rows[0].value


def test_five_cards_are_the_total_on_every_step():
    assert CARDS == 5 and all(s.ledger.total == 5 for s in _act().values())


def test_the_supply_steps_at_115_and_200_volts_and_nowhere_between():
    assert [gives(v) for v in (90, 114, 115, 199, 200, 264)] == [1200, 1200, 1500, 1500, 2400, 2400]
    assert {covered(v) for v in range(115, 200)} == {3}


def test_the_number_of_cards_follows_from_volts_and_watts():
    assert [covered(v) for v in (100, 120, 208, 230)] == [2, 3, 5, 5]
    for volts in (100, 120, 208, 230):
        n = covered(volts)
        assert asks(n) <= gives(volts) and (n == CARDS or asks(n + 1) > gives(volts))
    assert _fed("An office in Denver") == 3 and _fed("A trade fair in Tokyo") == 2 and _fed("On to Frankfurt") == 5


def test_a_fourth_card_is_200_watts_too_many():
    s = _act()["The fourth card all the same"]
    assert asks(4) - gives(120) == 200 and s.ledger.rows[0].value == 3
    assert [r.value for r in s.ledger.rows] == [3, 1, 1]
    assert next(k for k in s.looks if k.region_id == "card-4").tone == "warn"


def test_small_cards_run_on_every_outlet():
    assert all(covered(v, 50) == FITS[50] == 7 for v in range(90, 265))
    assert asks(7, 50) == 850


def test_two_of_600_need_200_volts():
    assert (covered(120, 600), covered(208, 600)) == (1, 2)


def test_the_wall_gives_more_than_arrives_and_never_over_16_amperes():
    assert (from_the_wall(asks(3)), from_the_wall(asks(5))) == (1522, 2174)
    assert round(amps(asks(3), 120), 1) == 12.7 and round(amps(asks(5), 230), 1) == 9.5
    assert all(amps(asks(covered(v)), v) < 16 for v in (100, 120, 208, 230))


def test_a_smaller_processor_buys_no_card_on_an_american_outlet():
    cells = {c.key: c.ledger.rows[0].value for c in WHAT_IF.cells}
    assert cells["2-1-0"] == cells["2-1-1"] == 3
