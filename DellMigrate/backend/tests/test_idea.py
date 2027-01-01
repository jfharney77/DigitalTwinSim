"""Dell Migrate's one idea: files move, programs don't, and wiping makes that final."""

from app.engine import ACT_PHASE, WHAT_IF, running, simulate, where
from app.facts import FILES_GB, KEYS_ONLY_THERE, PROGRAMS, PROGRAMS_GB, TOTAL_GB


def _rows(label):
    return [r.value for s in simulate() if s.label == label for r in s.ledger.rows]


def _runs(s):
    return int(s.readouts[0].value.split(" of ")[0])


def test_everything_on_the_old_pc_is_counted_on_every_step():
    assert all(s.ledger.total == TOTAL_GB == 300 for s in simulate() if s.phase == ACT_PHASE)


def test_all_files_across_and_no_program_runs():
    s = next(s for s in simulate() if s.label == "Everything is across, and nothing runs")
    assert _rows(s.label) == [220, 80, 0] and _runs(s) == 0


def test_moving_never_makes_a_program_run():
    act = [s for s in simulate() if s.phase == ACT_PHASE]
    for a, b in zip(act, act[1:]):
        if a.ledger.rows[0].value != b.ledger.rows[0].value:
            assert _runs(a) == _runs(b) == 0
    assert running(PROGRAMS, KEYS_ONLY_THERE, False, True) == 0


def test_nothing_is_gone_until_the_old_pc_is_wiped():
    act = [s for s in simulate() if s.phase == ACT_PHASE]
    assert [s.ledger.rows[2].value for s in act] == [0, 0, 0, 0, 80]


def test_wiping_loses_whatever_was_only_there():
    for moved in range(0, FILES_GB + 1, 10):
        assert where(moved, PROGRAMS_GB, True) == (moved, 0, TOTAL_GB - moved)


def test_installing_first_saves_every_key():
    late = [c for c in WHAT_IF.cells if c.key.endswith("-1")]
    assert late and all(c.tone == "good" for c in late)
