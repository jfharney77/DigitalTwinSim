"""The 7960 Tower's one idea: the project goes in the safe, and somebody has to ask what stayed."""

import pytest

from app.engine import ACT_PHASE, STATES, WHAT_IF, book, left_behind, simulate
from app.facts import CACHE_GB, DRIVE_GB, NETWORK_GBPS, PROJECT_BAYS, PROJECT_GB, SCRAPS_GB

OFF, SAFE, STAYED, ALL = "Shut down before anything is pulled", "The project goes in the safe", "What stayed behind", "The next evening, the system drive goes too"


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _step(label):
    return next(s for s in _act() if s.label == label)


def _reading(label, region):
    return next(k.text for k in _step(label).looks if k.region_id == region)


def test_the_ledger_holds_the_project_and_from_the_evening_on_its_copies():
    labels = [s.label for s in _act()]
    for i, s in enumerate(_act()):
        assert s.ledger.total == PROJECT_GB + (left_behind() if i >= labels.index(SAFE) else 0), s.label
    assert {tuple(r.value for r in book(x).rows) for x in STATES} == {(5000, 0, 0, 0), (0, 5000, 0, 0), (0, 0, 5000, 0)}
    assert [[r.value for r in _step(x).ledger.rows] for x in (SAFE, STAYED, ALL)] == [[0, 0, 5000, 210], [0, 0, 5000, 210], [0, 0, 5210, 0]]


def test_the_machine_is_shut_down_before_a_drive_moves_either_way():
    acts = _act()
    for before, after in zip(acts, acts[1:]):
        was, now = before.ledger.rows, after.ledger.rows
        if was[2].value != now[2].value:
            assert was[0].value == 0 and now[0].value == 0, f"{after.label}: pulled from a running machine"
        if now[0].value:
            assert was[1].value == PROJECT_GB, f"{after.label}: the drives go in before the power"
    labels = [s.label for s in acts]
    assert labels.index(OFF) == labels.index(SAFE) - 1


def test_the_last_steps_say_what_stayed_and_it_is_not_empty():
    assert left_behind() == CACHE_GB + SCRAPS_GB == 210
    assert _reading(SAFE, "bay-1") == _reading(SAFE, "left") == "210 GB of copies"
    assert {r.value for r in _step(STAYED).readouts} == {"0 GB", "200 GB", "10 GB"}


def test_nobody_is_told_what_stays_before_the_project_is_in_the_safe():
    labels = [s.label for s in _act()]
    assert all(_reading(name, "left") == "not counted yet" for name in labels[:labels.index(SAFE)])


def test_only_taking_the_system_drive_leaves_nothing():
    assert left_behind(cache_with_project=True) == SCRAPS_GB > 0 == left_behind(system_in_safe=True)
    for c in WHAT_IF.cells:
        assert (c.ledger.rows[1].value == 0) == c.key.endswith("-1"), c.key
    assert _reading(ALL, "bay-1") == "empty" and _reading(ALL, "left") == "nothing"


def test_the_project_needs_two_drives_and_a_copy_would_take_over_an_hour():
    assert DRIVE_GB < PROJECT_GB <= len(PROJECT_BAYS) * DRIVE_GB
    assert PROJECT_GB * 8 / NETWORK_GBPS / 60 == pytest.approx(66.7, abs=0.1)


def test_every_drive_is_in_one_place_and_what_leaves_a_bay_arrives_in_the_safe():
    for s in _act():
        said = {k.region_id: k.text for k in s.looks}
        for n in PROJECT_BAYS:
            assert sorted((said[f"bay-{n}"], said[f"place-{n}"])) == ["2,500 GB", "empty"], s.label
        assert (said["bay-1"] == "empty") == (said["place-1"] != "empty"), s.label
