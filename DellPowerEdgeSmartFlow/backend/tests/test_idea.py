"""Smart Flow's one idea: a place left open cools more than a place left empty and covered."""

from app.engine import ACT_PHASE, allowed, places, simulate
from app.facts import GRILLE, PLACES, WANTED_W


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _limit(state):
    return int(next(k.text for k in state.looks if k.region_id == "limit").split()[0])


def test_ten_places_on_every_step():
    assert all(s.ledger.total == PLACES == 10 for s in _act().values())
    assert _rows("Ten drives and two hot processors") == [10, 0, 0]
    assert _rows("Two drives left out, the holes covered") == [8, 0, 2]
    assert _rows("A grille where the covers were") == [8, 2, 0]


def test_350_watts_on_air_needs_two_open_places_and_a_cool_room():
    for air in range(PLACES + 1):
        for room in range(10, 46):
            assert (allowed(air, room) >= WANTED_W) == (air >= GRILLE and room <= 30)


def test_covering_a_place_never_helps():
    for room in (30, 35, 40):
        assert allowed(places(8, False)[1], room) == allowed(places(10, False)[1], room) < allowed(places(8, True)[1], room)


def test_a_warmer_room_never_allows_more():
    for air in (0, 2):
        limits = [allowed(air, c) for c in range(20, 50)]
        assert limits == sorted(limits, reverse=True)


def test_the_story_shows_dells_limits():
    act = list(_act().values())
    assert [_limit(s) for s in act] == [300, 300, 350, 300, 350]


def test_never_more_than_eight_drives_with_the_grille():
    assert places(10, True) == (8, 2, 0)
    assert all(s.ledger.rows[0].value <= 8 for s in _act().values() if s.ledger.rows[1].value)
