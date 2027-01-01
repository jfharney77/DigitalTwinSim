"""Fault Resilient Memory's one idea: the house is insured, and the guests are not."""

from app.engine import ACT_PHASE, GUEST, UNDER, allowed, installed, simulate, split, still_running
from app.facts import MACHINE_GB, MACHINES, SHARE, SHARES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_memory_in_the_server_is_the_total_on_every_step():
    assert all(s.ledger.total == installed() == 512 for s in _act().values())


def test_the_copy_is_always_as_large_as_what_it_copies():
    for share in (0, *SHARES):
        ordinary, twice, copy = split(installed(), share)
        assert twice == copy and ordinary + twice + copy == 512
    assert split(512, SHARE) == (384, 64, 64)


def test_the_share_is_what_the_copy_costs_as_in_lenovos_example():
    ordinary, twice, _ = split(128, 0.25)
    assert ordinary + twice == 96


def test_the_same_fault_stops_all_forty_or_none():
    assert _rows("A spot breaks under the hypervisor") == [512, 0, 0]
    assert _rows("The same spot breaks again") == [384, 64, 64]
    assert still_running(0, UNDER) == 0
    assert all(still_running(s, UNDER) == MACHINES for s in SHARES)


def test_no_share_protects_a_guest():
    assert {still_running(s, GUEST) for s in (0, *SHARES)} == {39}


def test_only_eight_or_sixteen_modules_are_taken():
    assert [n for n in range(1, 17) if allowed(n)] == [8, 16]


def test_the_forty_still_fit_beside_the_copy():
    assert MACHINES * MACHINE_GB == 360 <= split(installed(), SHARE)[0]


def test_the_squares_say_what_the_ledger_says():
    for s in _act().values():
        cells = next(k for k in s.looks if k.region_id == "memory").cells
        assert sum(c.count for c in cells) * 8 == 512
        assert sum(c.count for c in cells if c.tone == "second") * 8 == s.ledger.rows[2].value
