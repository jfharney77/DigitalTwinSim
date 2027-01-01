"""The KB740's one idea: it writes where it was last told to, not where you look."""

from app.engine import ACT_PHASE, LINKS, SCREENS, WHAT_IF, desk_cm2, lands_on, simulate, stray
from app.facts import DEVICES, LINES, NOTICED_AFTER


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_thirty_lines_are_all_accounted_for_on_every_step():
    assert all(s.ledger.total == LINES == 30 for s in _act().values())


def test_text_goes_where_the_key_says_whatever_the_eyes_do():
    assert all(lands_on(c, e) == c for c in SCREENS for e in SCREENS)


def test_new_lines_only_ever_appear_on_the_connected_screen():
    before = {s: 0 for s in SCREENS}
    for s in list(_act().values())[:-1]:
        cells = {k.region_id: sum(c.count for c in k.cells) for k in s.looks if k.region_id in SCREENS}
        live = next(n.source for n in s.lines if n.source in LINKS.values())
        grown = {x for x in SCREENS if cells[x] > before[x]}
        assert grown == {x for x in SCREENS if LINKS[x] == live}
        before = cells


def test_six_lines_go_astray_and_stay_astray_after_the_key_is_pressed():
    assert _rows("The eyes move on, and the hands don't") == [20, NOTICED_AFTER, 4]
    assert _rows("Noticed after six lines") == [24, 6, 0]


def test_three_keyboards_lose_nothing_and_take_three_times_the_desk():
    assert _rows("The same morning with three keyboards") == [30, 0, 0]
    assert round(desk_cm2(1)) == 441 and round(desk_cm2(DEVICES)) == 1324 and round(desk_cm2(2)) == 883


def test_looking_up_sooner_never_makes_it_worse():
    for changes in (0, 2, 4, 14):
        for forgotten in range(changes + 1):
            lost = [stray(changes, forgotten, n) for n in (1, 3, 6, 10)]
            assert lost == sorted(lost) and lost[-1] <= LINES


def test_the_panel_agrees_with_the_story():
    assert stray(2, 1, NOTICED_AFTER) == 6
    assert [k.default for k in WHAT_IF.knobs] == [1, 1, 2]
