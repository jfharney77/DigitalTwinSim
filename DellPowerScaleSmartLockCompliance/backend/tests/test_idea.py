"""Compliance mode's one idea: with root given up on the first day, nobody deletes a locked file early."""

from app.engine import ACT_PHASE, FILLED, Cluster, ask_for_ordinary_mode, root_works, simulate, steal_password
from app.facts import CLUSTER_TB, ORDINARY_TB, RECORDS_TB


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_cluster_is_300_tb_on_every_step():
    assert all(s.ledger.total == CLUSTER_TB == 300 for s in _act().values())


def test_the_trace_is_the_spec_s_table_and_the_way_out():
    rows = [[r.value for r in s.ledger.rows] for s in _act().values()]
    assert rows == [[0, 0, 300], [120, 60, 120], [120, 0, 180], [120, 60, 120], [120, 60, 120], [120, 0, 180]]


def test_no_step_lowers_what_is_locked():
    locked = [s.ledger.rows[0].value for s in _act().values()]
    assert locked == sorted(locked)


def test_nothing_brings_root_back_on_a_strict_cluster():
    assert not root_works(FILLED) and not root_works(ask_for_ordinary_mode(FILLED)) and ask_for_ordinary_mode(FILLED) == FILLED
    for s in _act().values():
        assert next(k.text for k in s.looks if k.region_id == "root") in ("gone", "still gone")


def test_the_same_theft_takes_everything_where_root_is_left():
    ordinary = Cluster(strict=False, locked=RECORDS_TB, ordinary=ORDINARY_TB)
    assert steal_password(FILLED).locked == RECORDS_TB and steal_password(FILLED).ordinary == 0
    assert steal_password(ordinary) == Cluster(strict=False)


def test_a_lock_that_has_run_out_protects_nothing():
    assert steal_password(FILLED, expired=True).locked == 0
