"""The program's one idea: a key press needs a running program at the other end, and a restarting computer has none."""

from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, SQUARE, arrives, misses, reached, simulate
from app.facts import LINK_BACK, LOADING, QUESTION, TOTAL, WORK_AFTER, WORK_BEFORE


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_three_figures_add_to_600_at_every_second():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[0, 0, 600], [300, 0, 300], [300, 120, 180], [300, 180, 120], [420, 180, 0]]
    assert TOTAL == 600 == WORK_BEFORE + QUESTION + LOADING + LINK_BACK + WORK_AFTER
    for t in range(TOTAL + 1):
        assert sum(reached(t)) == TOTAL and min(reached(t)) >= 0


def test_a_key_arrives_only_with_both_programs_and_one_network():
    assert [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1) if arrives(bool(a), bool(b), bool(c))] == [(1, 1, 1)]


def test_the_switch_box_reaches_the_computer_on_every_step():
    for s in _act():
        cells = [run.tone for k in s.looks if k.region_id == "ten-minutes" for run in k.cells for _ in range(run.count)]
        assert len(cells) == 2 * TOTAL // SQUARE and "warn" not in cells[TOTAL // SQUARE:]
    assert misses(True, False, "it restarts and asks, no other keyboard") == 0


def test_while_the_question_stands_the_key_gets_lost():
    s = next(s for s in _act() if s.label == "Nobody there to type")
    assert not next(n for n in s.lines if n.target == "receiver").moving
    assert next(k for k in s.looks if k.region_id == "receiver").text == "not running"


def test_no_picture_crosses_the_network():
    assert not {k.text for s in simulate() for k in s.looks if k.region_id == "network"} & {"picture", "video"}
    assert any(s.label == "Not shared" and "picture" in s.value for s in ANATOMY.stats)
