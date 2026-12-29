"""The module's one idea: ask the array whether a silent server still writes, and never let a disk have two writers."""

from itertools import product

from app.engine import ACT_PHASE, WHAT_IF, count, day, home, simulate, writers
from app.facts import DATABASES, SILENT

CASES = list(product((False, True), repeat=3))


def _rows():
    return [[r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE]


def test_the_twelve_databases_are_all_accounted_for():
    assert _rows() == [[12, 0, 0], [8, 4, 0], [8, 4, 0], [8, 0, 4], [12, 0, 0], [8, 4, 0]]
    assert all(s.ledger.total == DATABASES == 12 for s in simulate() if s.ledger)


def test_no_disk_ever_has_two_writers():
    # Whatever the array was asked, and even if the server turns out to be alive.
    for module, labelled, writing in CASES:
        for m in day(module, labelled, writing):
            for disk in range(DATABASES):
                assert len(writers(m, disk, alive=True)) <= 1


def test_a_server_is_cut_off_before_its_databases_start_elsewhere():
    moments = day(True, True, False)
    lost = [d for d in range(DATABASES) if home(d) == SILENT]
    first_cut = next(i for i, m in enumerate(moments) if all(SILENT not in m.allowed[d] for d in lost))
    first_start = next(i for i, m in enumerate(moments) if any(m.placed[d] not in (None, SILENT) for d in lost))
    assert first_cut < first_start


def test_without_the_label_or_with_writes_going_on_nothing_moves():
    for module, labelled, writing in CASES:
        settled = module and labelled and not writing
        assert count(day(module, labelled, writing)[-1]) == ((12, 0, 0) if settled else (8, 4, 0))


def test_the_other_two_servers_end_up_with_six_each():
    placed = day(True, True, False)[-1].placed
    assert [placed.count(s) for s in range(3)] == [6, 0, 6]


def test_the_panel_never_moves_a_database_that_is_still_being_written():
    for cell in WHAT_IF.cells:
        module, what, state = (int(i) for i in cell.key.split("-"))
        if what != 2 and state == 1:
            assert cell.ledger.rows[1].value == 4, cell.key
