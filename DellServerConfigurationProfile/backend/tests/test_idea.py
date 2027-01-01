"""The configuration profile's one idea: the same file helps a new server and empties a working one."""

from app.engine import ACT_PHASE, WHAT_IF, apply, hours, simulate
from app.facts import DRIFTED, SERVERS


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_twenty_servers_are_the_total_on_every_step():
    assert all(s.ledger.total == SERVERS == 20 for s in _act())


def test_the_story_in_numbers():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[1, 19, 0], [20, 0, 0], [16, 4, 0], [16, 0, 4], [20, 0, 0]]


def test_a_file_without_the_disks_never_empties_a_server():
    assert all(apply(n, work, False)[2] == 0 for n in range(SERVERS + 1) for work in (True, False))


def test_the_full_file_empties_only_servers_at_work():
    assert apply(19, False, True) == (19, 0, 0)
    assert apply(DRIFTED, True, True) == (0, 0, DRIFTED)


def test_after_any_file_nobody_differs_in_the_parts_that_were_used():
    assert all(apply(n, work, disks)[1] == 0 for n in range(SERVERS + 1) for work in (True, False) for disks in (True, False))


def test_settings_look_perfect_on_the_step_that_does_the_harm():
    harm = _act()[3]
    looks = {k.region_id: k for k in harm.looks}
    assert looks["settings"].text == "20 of 20 alike" and looks["settings"].tone == "good"
    assert looks["data"].text == "4 emptied" and looks["data"].tone == "warn"


def test_only_one_kind_of_choice_does_harm():
    assert {c.key.split("-", 1)[1] for c in WHAT_IF.cells if c.ledger.rows[2].value} == {"1-0"}


def test_one_hour_in_place_of_twenty():
    assert hours(True) == 20 and hours(False) == 1
