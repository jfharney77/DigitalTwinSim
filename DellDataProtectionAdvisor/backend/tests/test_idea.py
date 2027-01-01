"""The Advisor's one idea: a machine that is never tried never fails, so only a second list shows it."""

from app.engine import ACT_PHASE, WHAT_IF, share, simulate, sort_machines
from app.facts import BRANCH, MACHINES, ONLY_VMWARE, TOLD


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_four_figures_add_to_400_on_every_step():
    rows = [[r.value for r in s.ledger.rows] for s in _act()]
    assert rows == [[356, 4, 0, 40], [360, 0, 0, 40], [360, 0, 30, 10], [384, 0, 6, 10], [384, 0, 16, 0]]
    assert all(s.ledger.total == MACHINES == 400 for s in _act())


def test_the_report_counts_its_own_jobs_and_never_falls_for_a_machine_it_does_not_know():
    said = [next(r.value for r in s.readouts if r.label == "The backup report says") for s in _act()]
    assert said == ["98.9%", "100%", "100%", "100%", "100%"]
    assert share(360, 400) == "90%" and share(356, 400) == "89%"
    assert all("100%" in c.headline for c in WHAT_IF.cells)


def test_a_machine_is_noticed_only_when_a_list_that_holds_it_is_connected():
    assert sort_machines(ONLY_VMWARE, BRANCH, 0) == (0, 40)
    assert sort_machines(ONLY_VMWARE, BRANCH, 1) == (30, 10)
    assert sort_machines(ONLY_VMWARE, BRANCH, 2) == (40, 0)


def test_comparing_never_saves_a_machine():
    before, after = _act()[1], _act()[2]
    assert before.ledger.rows[0].value == after.ledger.rows[0].value == TOLD
    # nothing runs from the Advisor to anything: it reads
    assert not [n for s in simulate() for n in s.lines if n.source == "advisor"]
