"""The one idea: a setting that seals whoever can be sealed, and lets the others in as before."""

from app.engine import ACT_PHASE, fate, reachable, simulate
from app.facts import COMPUTERS, OLD, SHARES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def _reach(label):
    return next(r.value for r in _act()[label].readouts if r.label.startswith("shares"))


def test_all_computers_are_the_total_on_every_step():
    assert all(s.ledger.total == COMPUTERS == 100 for s in _act().values())


def test_the_five_states():
    assert _rows("As delivered") == [0, 100, 0]
    assert _rows("Encryption is switched on") == [33, 67, 0]
    assert _rows("The setting is on, and eight are open") == [92, 8, 0]
    assert _rows("Nothing unsealed gets in") == [92, 0, 8]
    assert _rows("A side door with one folder") == [92, 8, 0]


def test_the_same_count_reaches_less_by_the_side_door():
    assert _reach("The setting is on, and eight are open") == "12 of 12"
    assert _reach("A side door with one folder") == "1 of 12"
    assert reachable(OLD, False) == SHARES and reachable(OLD, True) == 1 and reachable(0, True) == 0


def test_an_old_computer_is_never_sealed():
    for old in range(COMPUTERS + 1):
        for encrypt in (False, True):
            for reject in (False, True):
                sealed, open_, away = fate(old, encrypt, reject)
                assert sealed <= COMPUTERS - old and sealed + open_ + away == COMPUTERS


def test_the_second_setting_does_nothing_alone_and_with_the_first_nobody_is_readable():
    for old in range(COMPUTERS + 1):
        assert fate(old, False, True) == fate(old, False, False)
        assert fate(old, True, True)[1] == 0
