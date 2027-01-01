"""PowerShare's one idea: a sleeping laptop shares down to a line, and a laptop that is off shares nothing."""

from app.engine import ACT_PHASE, LAPTOP_WH, WHAT_IF, phone_needs, share, simulate
from app.facts import GIVES, HALF, PHONE_WH, QUARTER


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_morning_charge_is_the_total_on_every_step():
    assert all(s.ledger.total == LAPTOP_WH == 54 for s in _act().values())


def test_a_phone_never_takes_the_battery_below_the_line():
    for keep in (QUARTER, HALF):
        for phones in range(10):
            assert share(phones, keep)[0] >= keep * LAPTOP_WH


def test_one_phone_costs_a_third_and_the_line_gives_the_rest():
    assert phone_needs() == 18 == LAPTOP_WH / 3
    assert _rows("The line is reached") == [27, 22.5, 4.5]
    assert _rows("The same morning, with the line at a quarter") == [13.5, 33.75, 6.75]


def test_off_or_hibernating_on_battery_nothing_leaves_the_laptop():
    for state in ("hibernating", "shut down"):
        assert GIVES[state] == (False, True) and share(3, QUARTER, state) == (54, 0, 0)
    assert share(3, None) == (54, 0, 0)


def test_the_socket_without_the_sign_never_gives_anything():
    for s in simulate():
        assert not any("plain-socket" in (n.source, n.target) for n in s.lines)
        assert all(k.tone == "off" for k in s.looks if k.region_id == "plain-socket")


def test_two_full_phones_need_sleep_and_the_line_at_a_quarter():
    full = {c.key for c in WHAT_IF.cells if c.key.endswith("-1") and c.ledger.rows[1].value == 2 * PHONE_WH}
    assert full == {"0-0-1"}
