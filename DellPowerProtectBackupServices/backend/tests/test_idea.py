"""One idea: a mailbox lives as long as its licence, and a copy as long as its own contract."""

from app.engine import ACT_PHASE, KEEP, fate, shelves, simulate
from app.facts import FETCH_DAYS, FREE_SHARE, HOLD_DAYS, LEAVERS, PEOPLE


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows():
    return [tuple(int(r.value) for r in s.ledger.rows) for s in _act().values()]


def test_the_story_is_the_specs_and_adds_to_a_thousand():
    assert _rows() == [(1000, 0, 0, 0), (900, 100, 0, 0), (900, 0, 100, 0), (910, 0, 90, 0), (910, 0, 0, 90)]
    assert all(sum(r) == PEOPLE for r in _rows())


def test_a_mailbox_is_held_for_at_most_30_days():
    assert [fate(d, None) for d in (0, HOLD_DAYS, HOLD_DAYS + 1)] == ["held", "held", "gone"]


def test_nothing_is_gone_while_the_rule_and_the_contract_hold():
    for day in range(HOLD_DAYS + 1, KEEP + 1, 7):
        assert fate(day, KEEP) == "copy"
    assert fate(KEEP + 1, KEEP) == "gone"


def test_the_end_of_the_contract_leaves_thirty_days():
    assert fate(1000 + FETCH_DAYS, KEEP, 1000) == "copy" and fate(1000 + FETCH_DAYS + 1, KEEP, 1000) == "gone"


def test_withdrawing_a_licence_never_changes_a_copy():
    looks = {name: {k.region_id: k for k in s.looks} for name, s in _act().items()}
    for name in ("Everybody works", "A branch closes, and the sand runs", "Day 31", "Ten come back"):
        assert looks[name]["copies"].text == "1,000 there"
    assert looks["The contract for the copies ends"]["copies"].text == "empty"


def test_without_the_service_all_hundred_are_gone_on_day_31():
    assert shelves(LEAVERS, 31, None) == (900, 0, 0, 100)


def test_ten_of_the_leavers_are_beyond_the_free_share():
    assert LEAVERS - FREE_SHARE * (PEOPLE - LEAVERS) == 10
