"""The R4715's one idea: the last quarter of the cores brings a tenth of the work, and more when the drives decide."""

import json

from app.engine import ACT_PHASE, SIZES, added, orders, reached, simulate, smallest_for
from app.facts import CPUS, IN_MEMORY, MOST_CORES, ON_DRIVES


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_reached_and_not_reached_are_the_whole_on_every_step():
    assert all(s.ledger.total == 100 for s in _act().values())
    assert [s.ledger.rows[0].value for s in _act().values()] == [42.4, 65.0, 89.7, 100.0, 81.4, 100.0]


def test_every_number_of_orders_is_one_the_report_printed():
    printed = {f"{n:,}" for n in [*IN_MEMORY.values(), *ON_DRIVES.values()]}
    assert {r.value for s in _act().values() for r in s.readouts if r.label == "orders a minute"} <= printed
    assert json.dumps(sorted(IN_MEMORY)) == json.dumps(sorted(ON_DRIVES)) == json.dumps(sorted(CPUS))


def test_what_each_eight_added_sums_to_the_largest_result():
    for on_drives in (False, True):
        assert sum(added(c, on_drives) for c in SIZES) == orders(MOST_CORES, on_drives)


def test_the_third_eight_add_most_after_the_first_and_the_last_add_least():
    assert added(24) == 279_984 > added(16) == 256_627 > added(32) == 116_285


def test_the_cache_doubles_at_the_step_that_gains_most():
    assert CPUS[24][2] == 2 * CPUS[16][2] and CPUS[24][2] == CPUS[32][2]


def test_the_last_eight_are_worth_nearly_twice_the_share_on_the_drives():
    in_memory, on_drives = 100 - reached(24), 100 - reached(24, True)
    assert round(in_memory, 1) == 10.3 and round(on_drives, 1) == 18.6 and 1.7 < on_drives / in_memory < 2


def test_the_same_need_takes_another_processor_when_the_data_is_on_the_drives():
    assert smallest_for(900_000, False) == 24 and smallest_for(900_000, True) == 32
    assert smallest_for(1_000_000, True) is None
