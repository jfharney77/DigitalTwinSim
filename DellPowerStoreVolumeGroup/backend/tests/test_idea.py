"""The volume group's one idea: with one shutter no booking is half in the copy, and all volumes go back together."""

from app.engine import ACT_PHASE, WHAT_IF, copy, goes_back, simulate, taken_at, under_way
from app.facts import BOOKINGS, PER_SECOND, SPREAD_SECONDS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_booking_is_counted_once_on_every_step():
    assert all(s.ledger.total == BOOKINGS == 1000 for s in _act().values())


def test_with_one_shutter_no_booking_is_ever_half():
    for rate in (1, 20, 200, 1000, 5000):
        assert copy(0, rate)[1] == 0
    assert all(c.ledger.rows[1].value == 0 for c in WHAT_IF.cells if c.key.startswith("0-"))


def test_the_half_ones_are_rate_times_the_time_between():
    assert copy(SPREAD_SECONDS) == (790, 200, 10) and copy(0) == (990, 0, 10)
    assert copy(0.25)[1] == 50 == round(PER_SECOND * 0.25)
    assert under_way(PER_SECOND) == 10
    assert all(c.ledger.rows[1].value > 0 for c in WHAT_IF.cells if not c.key.startswith("0-"))


def test_the_pictures_show_one_second_or_five_different_ones():
    assert set(taken_at(0)) == {5.0}
    assert len(set(taken_at(1.0))) == 5 and taken_at(1.0)[0] == 4.0 and taken_at(1.0)[-1] == 5.0


def test_with_one_shutter_a_single_volume_never_goes_back_alone():
    assert goes_back(True, True) == "all five" and goes_back(False, True) == "one by one"
    went = [n for n in _act()["One is damaged, and all five go back"].lines]
    assert len(went) == 5


def test_a_volume_added_since_blocks_putting_it_back_in_place():
    s = _act()["A sixth volume has joined since"]
    assert goes_back(True, False) == "nothing" and {(n.source, n.target) for n in s.lines} == {("copy", "clone")}


def test_the_price_is_paid_by_the_four_good_volumes():
    looks = {k.region_id: k.text for k in _act()["One is damaged, and all five go back"].looks}
    assert looks["data-3"] == "ruined" and sum(v == "goes back" for v in looks.values()) == 4
