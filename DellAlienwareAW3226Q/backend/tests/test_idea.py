"""The AW3226Q's one idea: a screen shows no more pictures than the computer makes."""

from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, draw_ms, missed, places, shown, simulate
from app.facts import BEYOND, DOTS, FAST_HZ, FAST_PRICE, THIS_HZ, THIS_PRICE


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows(label):
    return [r.value for r in next(s for s in _act() if s.label == label).ledger.rows]


def test_the_places_are_the_faster_screens_and_75_are_always_beyond():
    assert all(s.ledger.total == FAST_HZ == 240 and s.ledger.rows[2].value + s.ledger.rows[3].value == BEYOND == 75 for s in _act())
    assert all(sum(places(made)) == FAST_HZ and min(places(made)) >= 0 for made in range(0, 500))


def test_the_five_evenings():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[60, 105, 75, 0], [40, 125, 75, 0], [110, 55, 75, 0], [165, 0, 0, 75], [24, 141, 75, 0]]


def test_no_screen_shows_more_than_was_made():
    assert all(shown(made, hz) <= made for made in range(500) for hz in (THIS_HZ, FAST_HZ))


def test_the_faster_screen_shows_more_only_above_165():
    assert [made for made in range(400) if missed(made)][0] == THIS_HZ + 1 == 166
    assert missed(40) == missed(110) == missed(165) == 0 and missed(240) == missed(1000) == 75


def test_the_pictures_on_the_map_are_the_pictures_in_the_ledger():
    for s in _act():
        cells = {k.region_id: sum(c.count for c in k.cells if c.tone != "off") for k in s.looks}
        assert cells["this-screen"] == s.ledger.rows[0].value
        assert cells["beyond"] == s.ledger.rows[3].value
        assert cells["fast-screen"] == cells["this-screen"] + cells["beyond"]


def test_the_grids_hold_one_second_each():
    grids = {r.id: r.grid[0] * r.grid[1] for r in ANATOMY.regions if r.grid}
    assert grids == {"this-screen": THIS_HZ, "beyond": BEYOND, "fast-screen": FAST_HZ}


def test_the_numbers_in_the_prose():
    assert DOTS == 8_294_400 and round(DOTS * 30 * THIS_HZ / 1e9) == 41
    assert round(FAST_PRICE - THIS_PRICE) == 350 and round(BEYOND / FAST_HZ * 100) == 31
    assert draw_ms(THIS_HZ) == 6.1 and draw_ms(FAST_HZ) == 4.2
