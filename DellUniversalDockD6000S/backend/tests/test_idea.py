"""The dock's one idea: only what has changed is sent, which is little until everything moves."""

from app.engine import ACT_PHASE, BIG_FILM, CELLS, FILM, SCROLL, STILL, TYPING, WHAT_IF, _picture, changed, gbps, on_the_cable, simulate
from app.facts import CABLE_GBPS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_every_step_accounts_for_the_points_of_one_second():
    assert changed(SCROLL) == 3840 * 2160 * 60 == 497_664_000
    assert all(s.ledger.total == 497.7 for s in _act().values())


def test_the_five_steps_send_what_the_spec_says():
    assert [s.ledger.rows[0].value for s in _act().values()] == [0, 0.5, 49.8, 497.7, 0]


def test_a_still_picture_sends_nothing_on_any_number_of_screens():
    assert changed(STILL) == 0
    still = [c for c in WHAT_IF.cells if c.key.startswith("0-") and c.key.endswith("-0")]
    assert len(still) == 3 and all(c.ledger.rows[0].value == 0 and c.tone == "good" for c in still)


def test_typing_changes_one_point_in_a_thousand():
    assert round(changed(SCROLL) / changed(TYPING), -1) == 1000


def test_the_cable_never_carries_more_than_5():
    for doing in (STILL, TYPING, FILM, BIG_FILM, SCROLL):
        for screens in (1, 2, 3):
            assert on_the_cable(changed(doing) * screens) <= CABLE_GBPS
    assert round(gbps(changed(SCROLL)), 1) == 11.9


def test_one_whole_screen_of_film_fits_and_two_do_not():
    assert gbps(changed(BIG_FILM)) < CABLE_GBPS < 2 * gbps(changed(BIG_FILM))


def test_without_the_driver_no_screen_shows_anything():
    looks = {k.region_id: k for k in _act()["The laptop starts again"].looks}
    assert {looks[f"screen-{i}"].text for i in (1, 2, 3)} == {"black"}
    assert all(c.ledger.rows[0].value == 0 and c.tone == "off" for c in WHAT_IF.cells if c.key.endswith("-1"))


def test_the_drawn_film_is_a_quarter_of_the_picture():
    assert sum(n for t, n in _picture(FILM) if t == "on") * 4 == CELLS == sum(n for _, n in _picture(FILM))
