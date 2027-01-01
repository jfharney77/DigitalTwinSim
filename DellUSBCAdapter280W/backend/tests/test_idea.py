"""One idea: everybody gets what the rules allow, and only Dell with Dell gets more."""

from app.engine import ACT_PHASE, QUEUE, WHAT_IF, flowing, hours, simulate
from app.facts import ADAPTER_W, DELL_A, LADDER, OLD_CAP_W, RULES_A, RULES_W


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_rows_add_to_280_and_follow_the_queue():
    rows = [tuple(int(r.value) for r in s.ledger.rows) for s in _act().values()]
    assert rows == [(100, 0, 180, 0), (140, 0, 140, 0), (240, 0, 40, 0), (240, 40, 0, 0), (240, 0, 0, 40), (96, 0, 0, 184)]
    assert all(sum(r) == ADAPTER_W for r in rows)


def test_nobody_but_dell_with_dell_gets_past_the_rules():
    for want in range(0, 400, 20):
        for dell_charger in (False, True):
            for dell_laptop in (False, True):
                got = flowing(want, ADAPTER_W, dell_charger=dell_charger, dell_laptop=dell_laptop)
                assert got <= (ADAPTER_W if dell_charger and dell_laptop else RULES_W) and got <= want


def test_only_dell_with_dell_has_a_row_beyond_the_rules():
    assert {c.key[:3] for c in WHAT_IF.cells if c.ledger.rows[1].value} == {"0-4"}


def test_volts_times_amperes_are_the_watts():
    assert all(volts * RULES_A == watts for volts, watts in LADDER.items())
    assert round(48 * DELL_A) == ADAPTER_W


def test_below_240_watts_the_battery_is_never_needed_with_a_full_charger():
    assert all(flowing(want, RULES_W, dell_charger=False, dell_laptop=True) == want for want in range(0, RULES_W + 1, 10))


def test_the_gap_in_hours_of_battery():
    assert hours(40) == 2.4 and round(hours(ADAPTER_W - OLD_CAP_W) * 60) == 31


def test_the_page_says_that_the_cap_is_not_known_for_this_laptop():
    text = _act()["Perhaps the laptop takes even less"].description
    assert "no figure was found" in text and QUEUE["dell"] == ADAPTER_W
