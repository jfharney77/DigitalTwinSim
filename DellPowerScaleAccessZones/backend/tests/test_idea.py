"""Access zones' one idea: a number used twice does harm only where two lists meet over the same folder."""

from app.engine import ACT_PHASE, PEOPLE, SQUARE, WHAT_IF, at_risk, simulate
from app.facts import FIRST_FIRM, SECOND_FIRM, SHARED_TB, USED_TWICE


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_story_has_the_numbers_of_the_spec():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[600, 400, 0], [900, 0, 100], [1000, 0, 0], [900, 0, 100], [1000, 0, 0]]
    assert [s.readouts[1].value for s in _act()] == ["0 TB"] * 4 + [f"{SHARED_TB} TB"]


def test_the_figures_add_to_1000_on_every_step():
    assert all(sum(r.value for r in s.ledger.rows) == PEOPLE == 1000 for s in _act())


def test_apart_nobody_opens_a_strangers_file_however_many_numbers_are_used_twice():
    assert all(at_risk(n, lists_meet=False) == 0 for n in range(SECOND_FIRM + 1))


def test_in_an_overlap_never_more_than_two_people_for_each_number():
    assert all(at_risk(n, lists_meet=True) <= 2 * n for n in range(SECOND_FIRM + 1))
    assert at_risk(USED_TWICE, lists_meet=True) == 100


def test_the_same_list_on_both_sides_or_a_windows_identity_puts_nobody_at_risk():
    assert at_risk(USED_TWICE, lists_meet=True, same_list=True) == 0
    assert at_risk(USED_TWICE, lists_meet=True, writes="windows") == 0


def test_the_disk_writes_the_same_number_before_and_after_the_wall():
    assert {k.text for s in _act() for k in s.looks if k.region_id == "on-the-disk"} == {"1001"}


def test_the_squares_are_the_people():
    for s in _act():
        by = {k.region_id: sum(c.count for c in k.cells) for k in s.looks}
        assert (by["first-firm"] * SQUARE, by["second-firm"] * SQUARE) == (FIRST_FIRM, SECOND_FIRM)


def test_the_panel_never_puts_more_people_at_risk_than_there_are():
    assert all(c.ledger.total == PEOPLE for c in WHAT_IF.cells)
