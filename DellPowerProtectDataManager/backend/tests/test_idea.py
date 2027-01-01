"""The PowerProtect Data Manager twin's one idea: a copy with no pause, for as long as the floor allows it."""

from itertools import product

from app.engine import ACT_PHASE, NONE, TRANSPARENT, VMWARE, first_copy, hour, simulate, way
from app.facts import CARRIES_IT, DISK_CELLS, HOUR_S, SLOW_S, STILL_S


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_an_hour_is_an_hour():
    assert all(s.ledger.total == HOUR_S == 3600 for s in _act().values())
    assert [_rows(label) for label in _act()] == [[3600, 0, 0], [2999, 600, 1], [2641, 900, 59], [3420, 180, 0], [2641, 900, 59]]


def test_the_transparent_way_never_stops_the_machine():
    for machine in SLOW_S:
        assert hour(TRANSPARENT, machine)[2] == 0 and hour(TRANSPARENT, machine)[1] * 5 == SLOW_S[machine]


def test_the_host_decides_and_not_the_policy():
    for policy, version in product((NONE, VMWARE, TRANSPARENT), CARRIES_IT):
        used = way(policy, version)
        assert used == policy or (policy == TRANSPARENT and version == "9.0" and used == VMWARE)
    busy, upgraded = "The usual way, on a busy one", "An upgrade underneath"
    assert _rows(busy) == _rows(upgraded)
    says = {r.label: r.value for r in _act()[upgraded].readouts}
    assert says["the policy says"] == "Transparent" and says["the way it is done"] == "VMware's way"


def test_a_change_of_way_starts_with_a_full_backup():
    for a, b in product((VMWARE, TRANSPARENT), repeat=2):
        assert first_copy(a, b) == ("changes" if a == b else "everything")
    disk = {k.region_id: k for k in _act()["An upgrade underneath"].looks}["disk"]
    assert [(c.tone, c.count) for c in disk.cells] == [("on", DISK_CELLS)]


def test_the_long_stop_is_the_one_in_dells_article():
    assert STILL_S["busy"] == 59
