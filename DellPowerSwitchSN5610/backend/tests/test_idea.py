"""The SN5610's one idea: a lone jammed port borrows half the buffer, and every further jam shrinks the loan."""

import importlib.util
from pathlib import Path

import pytest

from app.engine import ACT_PHASE, HALF_MB, WHAT_IF, lasts_ms, share, simulate
from app.facts import ALPHA, BUFFER_MB, CAGES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_buffer_is_the_total_on_every_step():
    assert all(s.ledger.total == BUFFER_MB for s in _act().values())


def test_the_specs_numbers():
    assert _rows("Nothing is waiting") == [0, 0, 160]
    assert _rows("One port jams on its own") == [80, 0, 80] == _rows("Six clear, and the loan is back")
    assert _rows("Two more ports jam") == [40, 80, 40]
    assert _rows("Seven ports are jammed") == [20, 120, 20]
    assert [round(lasts_ms(share(n)), 3) for n in (1, 3, 7)] == [0.8, 0.4, 0.2]


def test_a_port_never_holds_more_than_alpha_times_what_is_free():
    for a in (0.25, 0.5, 1.0, 2.0, 8.0):
        for n in range(1, CAGES + 1):
            q = share(n, a)
            assert q == pytest.approx(a * (BUFFER_MB - n * q))


def test_the_first_share_never_grows_when_another_port_jams():
    shares = [share(n) for n in range(1, CAGES + 1)]
    assert shares == sorted(shares, reverse=True)


def test_the_rule_is_the_one_physicsfabric_uses():
    path = Path(__file__).resolve().parents[3] / "PhysicsFabric/backend/app/buffer.py"
    spec = importlib.util.spec_from_file_location("physicsfabric_buffer", path)
    fabric = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fabric)
    for n in (1, 3, 7, 64):
        assert fabric.dt_steady(BUFFER_MB, ALPHA, n)[0] == pytest.approx(share(n))


def test_the_wall_shields_the_first_port_and_wins_from_the_fourth_jam_on():
    behind_wall = {next(k.text for k in s.looks if k.region_id == "walled-first") for s in _act().values()} - {"0 MB"}
    assert behind_wall == {"40 MB"}
    assert [n for n in range(1, 10) if share(n) > share(1, pool=HALF_MB)] == [1, 2]
    assert share(3) == share(1, pool=HALF_MB)


def test_with_the_others_on_its_own_side_the_wall_never_helps():
    near = {c.key: c.ledger.rows[0].value for c in WHAT_IF.cells}
    for j in range(8):
        for a in range(5):
            assert near[f"{j}-{a}-2"] < near[f"{j}-{a}-0"]
