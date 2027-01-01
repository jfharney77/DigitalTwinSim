"""The one idea: the program guards the way to the caller and never the way into the room."""

import pytest

from app.engine import ACT_PHASE, audience, level, sides, simulate
from app.facts import DECAY_RANGE, FOLLOW_DB, OFFICE_DECAY, SEATS, TALK_DB


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_twelve_colleagues_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[0, 4, 8], [4, 0, 8], [4, 4, 4], [2, 2, 8], [0, 0, 12]]
    assert all(s.ledger.total == len(SEATS) == 12 for s in _act())


def test_the_squares_agree_with_the_ledger():
    for s in _act():
        cells = {}
        for k in s.looks:
            if k.region_id in ("near", "neighbors", "middle", "far"):
                for c in k.cells:
                    cells[c.tone] = cells.get(c.tone, 0) + c.count
        assert [cells.get(t, 0) for t in ("warn", "second", "off")] == [r.value for r in s.ledger.rows]


def test_a_louder_bar_never_lowers_the_number_who_hear_both():
    for decay in (*DECAY_RANGE, OFFICE_DECAY):
        counts = [audience(db, decay)[0] for db in range(45, 91)]
        assert counts == sorted(counts)


def test_with_a_headset_nobody_hears_the_caller():
    assert all(audience(None, d)[0] == 0 for d in (*DECAY_RANGE, OFFICE_DECAY))
    assert all(sides(None, m) <= 1 for m in SEATS)


def test_the_distances_in_the_text():
    assert [round(0.5 * 2 ** ((db - FOLLOW_DB) / OFFICE_DECAY), 1) for db in (59, 65, 71)] == [3.4, 7.6, 17.1]
    assert level(TALK_DB, 0.5) == TALK_DB and level(TALK_DB, 1) == pytest.approx(TALK_DB - OFFICE_DECAY)


def test_the_radio_reaches_the_caller_only_without_the_program():
    for s in _act():
        noise = [n for n in s.lines if n.tone == "warn" and n.target == "caller"]
        assert bool(noise) == (s.label == "A plain headset")
