"""Repository Manager's one idea: only what fits is packed, and it is right on the day it is packed."""

from app.catalog import CATALOG
from app.engine import ACT_PHASE, MOVING_TOTAL, pack, simulate
from app.facts import FITS, FITS_NEW_KIND, REPLACED_ON_A_MONDAY, SHELF


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_every_package_is_counted_once_and_a_monday_adds_only_the_successors():
    for whole in (True, False):
        for unlisted in range(4):
            for listed in range(4):
                for mondays in range(6):
                    counts = pack(whole, unlisted, listed, mondays)
                    assert min(counts) >= 0
                    assert SHELF <= sum(counts) <= SHELF + REPLACED_ON_A_MONDAY * mondays
                    if not mondays:
                        assert sum(counts) == SHELF
    assert MOVING_TOTAL and [s.ledger.total for s in _act().values()] == [4000, 4000, 4000, 4000, 4003]


def test_the_figures_of_the_story():
    assert [_rows(k) for k in _act()] == [[60, 3940, 0, 0], [60, 0, 3940, 0], [60, 0, 3932, 8], [68, 0, 3932, 0], [65, 3, 3932, 3]]


def test_a_server_that_is_not_listed_never_brings_a_package_in():
    for unlisted in range(4):
        useful, for_nothing, _, missing = pack(False, unlisted, 0, 0)
        assert useful == FITS and for_nothing == 0 and missing == FITS_NEW_KIND * unlisted


def test_nothing_is_out_of_date_without_a_monday():
    assert pack(False, 0, 2, 0)[1] == 0 and pack(True, 0, 0, 0)[3] == 0


def test_the_whole_shelf_forgives_a_bad_list_and_not_a_monday():
    assert pack(True, 3, 0, 0)[3] == 0 and pack(True, 3, 0, 1)[3] == REPLACED_ON_A_MONDAY


def test_power_supply_firmware_is_in_no_column_and_named_apart():
    assert all("supply" not in r.label.lower() for s in _act().values() for r in s.ledger.rows)
    assert "psu-firmware" in {o.id for c in CATALOG if c.id == "apart" for o in c.options}
