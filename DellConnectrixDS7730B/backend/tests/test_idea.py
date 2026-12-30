"""The DS-7730B's one idea: two links share a hole, and with it one part."""

from app.engine import ACT_PHASE, APART, TOGETHER, cut_off, in_use, simulate
from app.facts import DOUBLE, FIRST, HOLES, LINKS, LOT_DOUBLE, LOT_ORDINARY, LOTS_ORDINARY, ORDINARY

LOTS = [(FIRST + n * LOT_ORDINARY, d) for n in range(LOTS_ORDINARY + 1) for d in (False, True)]


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_holes_and_the_links_add_up():
    assert HOLES == 112 and LINKS == 128 == FIRST + LOTS_ORDINARY * LOT_ORDINARY + LOT_DOUBLE
    assert all(s.ledger.total == LINKS for s in _act().values())


def test_links_and_holes_stay_within_the_front_for_every_order():
    for ordinary, double in LOTS:
        for optics in (False, True):
            for pulled in range(DOUBLE + 1):
                lit, unpaid, dark, holes = in_use(ordinary, double, optics, pulled)
                assert lit + unpaid + dark == LINKS and min(lit, unpaid, dark) >= 0 and holes <= HOLES
                assert ordinary <= ORDINARY


def test_the_same_holes_carry_16_links_more_with_the_right_optic():
    assert _rows("Ordinary optics in the double holes") == [112, 0, 16]
    assert _rows("The double optics go in") == [128, 0, 0]
    assert in_use(96, True, False)[3] == in_use(96, True, True)[3] == 112


def test_pulling_a_part_darkens_exactly_what_is_in_it():
    for pulled in range(DOUBLE + 1):
        assert in_use(96, True, True)[0] - in_use(96, True, True, pulled)[0] == 2 * pulled
        assert in_use(96, True, False)[0] - in_use(96, True, False, pulled)[0] == pulled
    assert _rows("One link fails, and two go dark") == [126, 0, 2]


def test_only_a_server_with_both_paths_in_the_part_is_cut_off():
    assert cut_off(APART) == [] and cut_off(TOGETHER) == ["A"]
    reading = {k.region_id: k.text for k in _act()["The same repair, wired badly"].looks}
    assert reading["server-a"] == "no path" and reading["server-b"] == "2 paths"


def test_a_double_hole_with_an_ordinary_optic_shows_every_second_square_dark():
    cells = next(k.cells for k in _act()["Ordinary optics in the double holes"].looks if k.region_id == "double")
    assert [c.tone for c in cells] == ["on", "off"] * DOUBLE and all(c.count == 1 for c in cells)
