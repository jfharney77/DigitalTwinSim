"""The brake's one idea: it comes on by itself and lets go only if somebody takes the alarm back."""

from app.engine import ACT_PHASE, WHAT_IF, alarm_after, feed, simulate
from app.facts import SUPPLY_W, WANTS_W


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _says(label):
    return {k.region_id: k.text for k in _act()[label].looks}


def test_what_the_server_wants_is_the_total_on_every_step():
    assert all(s.ledger.total == WANTS_W == 1000 for s in _act().values())


def test_no_supply_ever_gives_more_than_it_can():
    assert all(max(feed(b, alarm)[:2]) <= SUPPLY_W for b, alarm in ((True, False), (True, True), (False, True)))
    assert feed(False, False)[0] > SUPPLY_W, "without the brake, supply A would be overloaded"


def test_with_the_earlier_firmware_the_alarm_outlives_the_trouble():
    assert alarm_after("out", True) and alarm_after("out", False)
    assert alarm_after("back", False) and not alarm_after("back", True) and not alarm_after("in", False)


def test_the_lights_are_the_same_on_a_good_day_and_with_the_brake_on():
    good, bad = _says("An ordinary day"), _says("The cord is back, and the alarm stays")
    assert good["light-a"] == bad["light-a"] == good["light-b"] == bad["light-b"] == "green"
    assert (good["work"], bad["work"]) == ("100%", "80%")
    assert _rows("The cord is back, and the alarm stays") == [400, 400, 200]


def test_exactly_one_case_is_slow_with_both_cords_in():
    slow = [c.key for c in WHAT_IF.cells if c.ledger.rows[2].value and c.ledger.rows[1].value]
    assert slow == ["0-2-0"]


def test_supplies_that_are_large_enough_need_no_brake():
    assert feed(False, True, 1100) == (1000, 0, 0)
