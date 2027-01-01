"""SmartDedupe's one idea: the space comes back when the round ends, and two things keep it from coming or staying."""

from app.engine import ACT_PHASE, WHAT_IF, after, round_days, simulate
from app.facts import DOUBLE_TB, NODES, SMALL_TB, WRITTEN_TB


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_what_people_wrote_is_the_total_on_every_step():
    assert all(s.ledger.total == WRITTEN_TB == 100 for s in _act().values())


def test_nothing_is_given_back_before_the_round_is_over():
    assert round_days(NODES) == 25
    assert all(after(d)[2] == 0 for d in range(25)) and after(25) == (70, 5, 25)


def test_an_older_snapshot_keeps_everything_however_long_one_waits():
    assert all(after(d, n, snapshot=True) == (70, 30, 0) for d in (0, 25, 39, 200) for n in (4, 20))


def test_small_files_are_never_replaced():
    assert all(c.ledger.rows[1].value >= SMALL_TB for c in WHAT_IF.cells)
    assert max(c.ledger.rows[2].value for c in WHAT_IF.cells) == DOUBLE_TB - SMALL_TB == 25


def test_two_weeks_of_work_cost_seven_of_the_twenty_five():
    assert _rows("The first round is finished") == [70, 5, 25]
    assert _rows("Two weeks of ordinary work") == [74, 8, 18]


def test_the_gain_only_shrinks_once_the_round_is_done():
    gains = [after(d)[2] for d in range(25, 60)]
    assert gains == sorted(gains, reverse=True) and all(sum(after(d)) == 100 or abs(sum(after(d)) - 100) < 1e-9 for d in range(60))
