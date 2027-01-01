"""The service's one idea: fewer tickets are better only down to the number of troubles."""

from app.engine import ACT_PHASE, NIGHT, TROUBLES, WHAT_IF, deduplicate, fold, likeness, messages, mixed, simulate
from app.facts import ALERTS, INCIDENTS, MESSAGES, SHOWN_ALERTS, SHOWN_EVENTS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_no_message_disappears():
    assert all(s.ledger.total == MESSAGES == 1700 for s in _act().values())
    counted = deduplicate(messages())
    assert sum(counted.values()) == MESSAGES and len(counted) == ALERTS == 29


def test_things_to_open_on_every_step():
    assert [s.ledger.rows[0].value for s in _act().values()] == [1700, 29, 3, 4, 2, 2]


def test_the_first_trouble_is_the_one_the_makers_show():
    mine = [a for a in NIGHT if a.trouble == "sign-in"]
    assert (len(mine), sum(a.messages for a in mine)) == (SHOWN_ALERTS, SHOWN_EVENTS)


def test_a_missing_hyphen_passes_at_75_percent_and_another_coast_does_not():
    assert likeness("us-east-2", "us-east2") >= 75 > likeness("us-east-2", "us-west-1")


def test_the_makers_rule_gives_one_ticket_for_each_trouble():
    assert len(fold()) == INCIDENTS == TROUBLES and mixed(fold()) == 0


def test_every_alert_is_in_one_ticket():
    for region in (100, 75, 50, 0):
        for service in (True, False):
            for window in (15, 30, 65):
                assert sorted(a for t in fold(region, service, window) for a in t) == sorted(NIGHT)


def test_a_looser_rule_never_makes_more_tickets():
    n = {(r, s, w): len(fold(r, s, w)) for r in (100, 75, 50, 0) for s in (True, False) for w in (15, 30, 65)}
    for (r, s, w), k in n.items():
        assert all(k >= n[(r2, s2, w2)] for (r2, s2, w2) in n if r2 <= r and s2 <= s and w2 >= w)


def test_fewer_tickets_than_troubles_always_hide_one():
    for region in (100, 75, 50, 0):
        for service in (True, False):
            for window in (15, 30, 65):
                got = fold(region, service, window)
                assert len(got) >= TROUBLES or mixed(got)


def test_the_hospitals_rule_is_in_the_panel():
    assert len(fold(100, True, 15)) == 6 and mixed(fold(100, True, 15)) == 0
    assert any(c.headline.startswith("6 tickets") for c in WHAT_IF.cells)
