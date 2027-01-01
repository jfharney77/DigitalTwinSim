"""The WB526's one idea: straightening makes the far edge larger and never sharper, and you are gone meanwhile."""

from app.engine import ACT_PHASE, CELLS, SLANTED, YOU, measured, pointed_at, points_per_mm, share, simulate, soft_rows, straightened, width_at
from app.facts import FAR_EDGE, NEAR_EDGE, POINTS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_picture_is_one_hundred_parts_on_every_step():
    assert all(s.ledger.total == 100 for s in _act().values())
    assert all(sum(n for _, n in runs) == CELLS for runs in (YOU, SLANTED, pointed_at(), straightened(False), straightened(True)))


def test_you_and_the_paper_are_never_in_the_picture_together():
    for label in _act():
        you, paper, _ = _rows(label)
        assert min(you, paper) == 0 < max(you, paper)


def test_the_squares_agree_with_the_points():
    assert measured() == 1_290_240 and measured() / POINTS == 0.35
    assert share(SLANTED, "on") == 35 and share(YOU, "second") == 40


def test_straightening_changes_the_share_and_never_the_measured_points():
    before, after = _act()["The camera is tipped forward"], _act()["Four corners, and the sheet is straight"]
    assert (_rows(before.label)[1], _rows(after.label)[1]) == (35, 80)
    points = [next(k for k in s.looks if k.region_id == "measured") for s in (before, after)]
    assert points[0].text == points[1].text == "1.29 million" and points[0].fill == points[1].fill


def test_the_far_edge_is_where_it_is_stretched_most():
    assert width_at(0) == FAR_EDGE and width_at(1) == NEAR_EDGE
    widths = [width_at(i / 10) for i in range(11)]
    assert widths == sorted(widths) and soft_rows() == 3


def test_a_hand_covers_an_eighth():
    assert _rows("A hand points at a line") == [0, 70, 30]
    assert measured(straightened(True)) == 1_128_960


def test_only_filling_more_of_the_picture_gives_more_points():
    near, far = points_per_mm(0.35, 297)
    assert abs(near - 6.03) < 0.01 and abs(near / far - 2) < 1e-9
    assert points_per_mm(0.65, 297)[1] > far > points_per_mm(0.35, 420)[1]
