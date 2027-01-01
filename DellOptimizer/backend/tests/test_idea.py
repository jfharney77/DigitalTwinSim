"""Dell Optimizer's one idea: the lock is told about faces, and a missing face is not a missing person."""

import inspect

from app import engine
from app.engine import ACT_PHASE, WHAT_IF, by_camera, by_clock, faces, locked, simulate, tally
from app.facts import BREAK_MIN, DAY_MIN, WALK_AWAY_MIN, WINDOWS_MIN


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _count(day):
    return DAY_MIN - day.count("exposed") - day.count("locked-out"), day.count("exposed"), day.count("locked-out")


def test_the_minutes_add_to_480_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[420, 60, 0], [474, 6, 0], [415, 6, 59], [474, 6, 0], [420, 60, 0]]
    assert all(s.ledger.total == DAY_MIN == 480 for s in _act())


def test_the_lock_is_told_only_what_the_camera_sees():
    assert list(inspect.signature(locked).parameters) == ["signal", "wait"]
    source = inspect.getsource(engine.locked)
    assert "ABSENT" not in source and "AT_BIG_SCREEN" not in source
    alone, turned = [False] * 20, [False] * 20
    assert locked(alone, 1) == locked(turned, 1), "an empty chair and a turned head are the same to it"


def test_a_shorter_wait_never_leaves_more_open_and_never_locks_out_less():
    days = [_count(engine.judge(locked(faces(True), w))) for w in range(1, 16)]
    assert all(a[1] <= b[1] and a[2] >= b[2] for a, b in zip(days, days[1:]))


def test_without_the_sensor_it_is_the_clock_again():
    assert by_camera(False, sensor=False) == by_clock() == by_camera(True, sensor=False)


def test_the_cells_are_the_ledger():
    tones = {"warn": 1, "on": 2}
    for s in _act():
        cells = [c for k in s.looks if k.region_id in ("morning", "afternoon") for c in k.cells]
        assert sum(c.count for c in cells) == DAY_MIN
        for tone, row in tones.items():
            assert sum(c.count for c in cells if c.tone == tone) == s.ledger.rows[row].value, s.label


def test_the_panel_uses_the_same_rule_as_the_day():
    assert tally(WALK_AWAY_MIN, BREAK_MIN, 60) == _count(by_camera(True))
    assert tally(WALK_AWAY_MIN, BREAK_MIN, 0) == _count(by_camera(False))
    assert tally(WINDOWS_MIN, BREAK_MIN, 0) == _count(by_clock())
    assert all(c.ledger.total == DAY_MIN for c in WHAT_IF.cells)
    assert tally(5, 15, 5)[2] == 0 and tally(3, 15, 5)[2] > 0, "a wait as long as the look away never locks out"
