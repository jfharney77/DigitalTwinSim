"""The XE5's one idea: for some buyers the product is that nothing changes."""

from app.engine import ACT_PHASE, WHAT_IF, in_transition, noticed, ordinary_tests, simulate, spans, xe_tests
from app.facts import LIFE, NOTICE, NOTICE_AT, TEST_COST, TRANSITION, UNCHANGED


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _look(s, region):
    return next(k for k in s.looks if k.region_id == region)


def test_every_month_adds_to_sixty():
    assert all(sum(spans(m)) == LIFE == 60 and min(spans(m)) >= 0 for m in range(LIFE + 1))
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[0, 51, 9], [12, 39, 9], [36, 15, 9], [45, 6, 9], [51, 0, 9], [60, 0, 0]]


def test_one_test_until_the_successor_is_approved():
    assert all(xe_tests(m) == 1 for m in range(LIFE)) and xe_tests(LIFE) == 2
    assert [ordinary_tests(m) for m in (0, 12, 36, 45, 51, 60)] == [1, 2, 4, 4, 5, 5]


def test_no_transition_without_notice():
    assert all(noticed(m) for m in range(LIFE + 1) if in_transition(m))
    assert NOTICE_AT + NOTICE == UNCHANGED == LIFE - TRANSITION == 51


def test_the_pc_inside_is_the_same_until_the_last_step():
    inside = [_look(s, "pc-inside").text for s in _act()]
    assert inside == ["the same"] * 5 + ["the new one"]


def test_the_money_in_the_prose():
    assert (ordinary_tests(36) - xe_tests(36)) * TEST_COST == 180_000
    assert (ordinary_tests(51) - xe_tests(51)) * TEST_COST == 240_000


def test_a_short_life_or_free_tests_gain_nothing():
    first = [c for c in WHAT_IF.cells if c.key.startswith(("0-", "1-1-", "1-2-")) or c.key.endswith("-0")]
    assert first and all("ordinary PC is the better buy" in c.headline for c in first)


def test_the_panel_and_the_story_count_the_same_tests():
    said = {c.key: c.headline for c in WHAT_IF.cells}
    assert "needed 5 rounds of tests and this one 2. That spares $180,000." in said["6-0-2"]
    assert "needed 4 rounds of tests and this one 1. That spares $180,000." in said["3-0-2"]
