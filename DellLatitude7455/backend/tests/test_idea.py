"""The Latitude 7455's one idea: programs can be translated, a driver can't."""

from app.engine import ACT_PHASE, after_a_year, simulate, sort_programs
from app.facts import ARM_NOW, NEED_DRIVER, PROGRAMS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_three_piles_hold_all_forty():
    assert all(s.ledger.total == PROGRAMS == 40 for s in _act().values())
    assert _rows("Forty programs, three piles") == [22, 16, 2] and _rows("A year on, thanks to other people") == [27, 12, 1]


def test_the_only_way_out_of_the_last_pile_is_a_version_for_arm():
    before = sort_programs(ARM_NOW, NEED_DRIVER)
    after = after_a_year(*before)
    assert after[1] <= before[1]
    assert after[0] - before[0] == (before[1] - after[1]) + (before[2] - after[2])


def test_a_second_start_translates_less_and_changes_no_pile():
    def blocks(label):
        return next(int(r.value.replace(",", "")) for r in _act()[label].readouts if r.label.startswith("blocks"))

    assert blocks("The second start is quicker") < blocks("Translated at the first start")
    assert _rows("The second start is quicker") == _rows("Translated at the first start")


def test_a_driver_never_passes_through_the_translator():
    for s in simulate():
        for n in s.lines:
            assert not {"translator", "driver"} <= {n.source, n.target}
            assert "needs-driver" != n.source or n.target == "driver"


def test_on_an_intel_laptop_all_forty_run():
    assert sort_programs(ARM_NOW, NEED_DRIVER, "intel") == (40, 0, 0)
