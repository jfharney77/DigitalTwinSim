"""The exchange's one idea: one lit lamp goes back, five dark ones stay."""

from itertools import product

from app.engine import ACT_PHASE, BATCH, CELLS, FAULTY, goes_back, simulate, sort_out
from app.facts import BETTER, CHEAPER, LAMPS, LARGE_ALIENWARE, TWO_LIT

LISTS = (BETTER, CHEAPER, TWO_LIT, LARGE_ALIENWARE)


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_story_has_the_numbers_of_the_spec():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[94, 6, 0], [94, 5, 1], [94, 4, 2], [93, 4, 3], [92, 5, 3]]
    assert [s.readouts[1].value for s in _act()] == ["1 lit, 14 dark", "1 lit, 8 dark", "0 lit, 8 dark", "0 lit, 8 dark", "0 lit, 9 dark"]


def test_the_figures_add_to_100_on_every_step():
    assert all(sum(r.value for r in s.ledger.rows) == BATCH for s in _act())


def test_on_the_better_list_no_monitor_with_a_lit_lamp_is_kept():
    assert all(goes_back(BETTER, lit, dark) for lit, dark in product(range(1, 9), range(15)))
    assert sort_out(FAULTY, BETTER).lit_left == 0


def test_never_for_five_dark_ones_and_always_for_six():
    assert not any(goes_back(a, 0, 5) for a in LISTS)
    assert goes_back(BETTER, 0, 6) and goes_back(CHEAPER, 0, 6) and not goes_back(LARGE_ALIENWARE, 0, 12)


def test_the_cheaper_list_never_exchanges_more():
    for lit, dark in product(range(9), range(15)):
        assert goes_back(BETTER, lit, dark) or not goes_back(CHEAPER, lit, dark)


def test_a_4k_screen_has_almost_25_million_lamps():
    assert LAMPS == 24_883_200


def test_the_two_drawings_show_as_many_faults_as_they_say():
    for s in _act():
        by = {k.region_id: k for k in s.looks}
        assert sum(c.count for c in by["dark-picture"].cells) == sum(c.count for c in by["white-picture"].cells) == CELLS
        assert by["white-picture"].text.startswith(str(sum(c.count for c in by["white-picture"].cells if c.tone == "off")))
