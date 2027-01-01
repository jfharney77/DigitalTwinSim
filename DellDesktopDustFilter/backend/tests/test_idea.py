"""The one idea: the reminder counts days, and knows nothing about dust or about the filter."""

from app.engine import ACT_PHASE, WHAT_IF, count, oldest, reminders, sent, simulate
from app.facts import CHOICES, COMPUTERS, WORKSHOP_FULL


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_all_computers_are_the_total_on_every_step():
    assert all(s.ledger.total == COMPUTERS for s in _act().values())


def test_the_figures_of_the_story():
    assert [_rows(label) for label in _act()] == [[60, 20, 20], [60, 20, 20], [80, 0, 20], [80, 0, 20], [60, 20, 20]]
    assert [int(s.readouts[0].value) for s in _act().values()] == [0, 100, 300, 60, 0]


def test_the_reminder_for_everyone_changes_nothing():
    assert _rows("The same day for everyone") == _rows("Nobody has set anything")


def test_more_dust_never_changes_the_number_of_reminders():
    said: dict[str, set[str]] = {}
    for cell in WHAT_IF.cells:
        said.setdefault(cell.key.rsplit("-", 1)[0], set()).add(cell.headline.split(". ")[0])
    assert all(len(first) == 1 for first in said.values())


def test_a_computer_without_a_filter_gets_as_many_as_one_with():
    for days in CHOICES:
        assert sent(None, None, days) == 20 * reminders(days) == sent(days, None, None)


def test_without_a_restart_there_is_no_message():
    assert all(reminders(days, restarts=False) == 0 for days in CHOICES)


def test_the_interval_has_to_be_shorter_than_the_time_to_fill():
    in_time = [days for days in CHOICES if count(days, None)[1] == 0]
    assert in_time == [15, 30] and oldest(60) >= WORKSHOP_FULL
