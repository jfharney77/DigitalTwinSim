"""The DS-8820B's one idea: an optic knows its own speed and the two before it, and no more."""

from app.engine import ACT_PHASE, CARDS_LATER, CARDS_THEN, GROUPS, count, link, simulate, speaks
from app.facts import CABLES, GENERATIONS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_cables_are_the_total_on_every_step():
    assert all(s.ledger.total == CABLES == 48 for s in _act().values())


def test_the_optics_know_what_broadcom_says_they_know():
    assert speaks(128) == (128, 64, 32) and speaks(64) == (64, 32, 16)


def test_every_speed_is_the_highest_both_ends_know():
    for optic in (64, 128):
        for card in GENERATIONS:
            speed, common = link(optic, card), set(speaks(optic)) & set(speaks(card))
            assert speed == (max(common) if common else 0)
    assert link(128, 16) == 0 and link(64, 16) == 16 and link(64, 128) == 64


def test_no_optic_reaches_more_than_two_generations_back():
    for optic in (64, 128):
        assert min(speaks(optic)) == optic / 4


def test_the_five_steps_count_as_the_spec_says():
    assert _rows("The 64G optic everywhere") == [0, 24, 16, 8, 0]
    assert _rows("The 128G optic everywhere") == [8, 16, 16, 0, 8]
    assert _rows("Eight of the older optic go back") == [8, 16, 16, 8, 0]
    assert _rows("The old servers are replaced") == _rows("A slower server reads from fast storage") == [16, 16, 16, 0, 0]


def test_changing_one_optic_changes_one_cable():
    for cards in (CARDS_THEN, CARDS_LATER):
        before = [(1, 128, c) for (_, _, n), c in zip(GROUPS, cards) for _ in range(n)]
        for i in range(len(before)):
            after = [*before[:i], (1, 64, before[i][2]), *before[i + 1:]]
            assert sum(abs(count(after)[k] - count(before)[k]) for k in count(before)) in (0, 2)
