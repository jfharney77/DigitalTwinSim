"""The rack controller's one idea: a clock trades water on the floor for servers that stop cleanly."""

from app.engine import ACT_PHASE, WHAT_IF, closes_at, liters, off_cleanly, simulate
from app.facts import CLOCK_S, LITERS_PER_MINUTE, LONGEST_S, SERVERS, SHUTDOWN_S

CLOCKS, NEEDS = (0, 30, 60, 90, 120, 180, 300), (30, 60, 90, 150, 240)


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _floor(label):
    return next(r.value for r in _act()[label].readouts if r.label == "on the floor")


def test_every_server_is_in_one_row_on_every_step():
    assert all(s.ledger.total == SERVERS == 36 for s in _act().values())


def test_liters_are_the_time_multiplied_by_the_leak():
    assert liters(SHUTDOWN_S) == SHUTDOWN_S / 60 * LITERS_PER_MINUTE == 0.75
    assert liters(CLOCK_S) == 1 and liters(LONGEST_S) == 2.5
    assert _floor("All off after 90 seconds, and then it closes") == "0.75 liters" and _floor("Nobody answers, and it closes anyway") == "1 liter"


def test_the_report_closes_the_valves_before_the_clock_ends():
    assert _rows("All off after 90 seconds, and then it closes") == [0, SERVERS, 0]
    assert closes_at(CLOCK_S, SHUTDOWN_S, "reports") == SHUTDOWN_S < CLOCK_S
    assert closes_at(300, 60, "reports") == 60


def test_the_valves_close_within_the_time_that_was_set_unless_the_console_asks_for_more():
    for clock in CLOCKS:
        for needs in NEEDS:
            assert closes_at(clock, needs, "reports") <= clock and closes_at(clock, needs, "silent") == clock <= LONGEST_S
    assert closes_at(30, 240, "asks") == 240 > 30


def test_with_the_clock_at_zero_no_server_stops_in_good_order():
    assert all(c.ledger.rows[1].value == 0 for c in WHAT_IF.cells if c.key.startswith("0-"))
    assert _rows("Clock at zero: the water stops at once") == [0, 0, SERVERS]


def test_the_clock_has_to_be_as_long_as_the_slowest_server_needs():
    for needs in NEEDS:
        enough = [c for c in CLOCKS if off_cleanly(closes_at(c, needs, "reports"), needs) == SERVERS]
        assert min(enough) == min(c for c in CLOCKS if c >= needs)


def test_a_silent_console_gets_water_and_no_clean_stop():
    assert _rows("Nobody answers, and it closes anyway") == [0, 0, SERVERS]
