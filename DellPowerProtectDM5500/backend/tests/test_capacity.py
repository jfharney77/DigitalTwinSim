"""The DM5500's capacity rules: DCI-247's table, recomputed, and the places
the pages read on 2026-12-19 add to or correct the spec."""

from __future__ import annotations

import inspect

import pytest

import app.capacity as capacity
from app.capacity import (
    BASE,
    FULL_SERVER,
    LADDER,
    MAX_USABLE_TB,
    SLOT_ROLES,
    Fitted,
    allowed_tb,
    cache_gb_per_tb,
    cache_tb,
    capacity_above_cache_tb,
    hardware_for,
    idle_hdds,
    last_step_tb,
    licensed_above_fitted_tb,
    raw_tb,
    rung_for,
    steps_between,
)
from app.engine import ARITHMETIC, slot_fill
from twinkit.testing import assert_engine_is_pure


def _with(n: int) -> Fitted:
    return Fitted(18, True, n)


def test_the_module_is_pure():
    assert_engine_is_pure(capacity)


def test_the_ladder_is_dells_rows():
    """The steps DCI-247 quotes from the 5.15 guide, typed out here so the
    generated ladder is checked against something it did not produce."""
    assert LADDER == (
        12, 24, 36, 48, 60, 72, 84, 96,
        108, 120, 132, 144,
        156, 168, 180, 192,
        204, 216, 228, 240, 256,
    )


def test_one_step_is_sixteen_because_256_is_not_a_multiple_of_twelve():
    assert 256 % 12 == 4
    steps = [last_step_tb(r) for r in LADDER]
    assert steps == [12] * 20 + [16] and sum(steps) == 256
    assert 252 not in LADDER


def test_raw_and_allowed_for_each_build():
    assert (raw_tb(BASE), allowed_tb(BASE)) == (96, 24)
    assert (raw_tb(FULL_SERVER), allowed_tb(FULL_SERVER)) == (216, 96)
    assert [raw_tb(_with(n)) for n in (1, 2, 3)] == [312, 408, 504]
    assert [allowed_tb(_with(n)) for n in (1, 2, 3)] == [144, 192, 256]
    assert [b - a for a, b in zip(MAX_USABLE_TB, MAX_USABLE_TB[1:])] == [48, 48, 64]


def test_the_ratios_the_spec_gives():
    assert allowed_tb(BASE) / raw_tb(BASE) == 0.25
    assert round(allowed_tb(FULL_SERVER) / raw_tb(FULL_SERVER), 2) == 0.44
    assert [b.usable_over_raw for b in ARITHMETIC.builds] == [0.25, 0.44, 0.46, 0.47, 0.51]


def test_the_cache_thins_as_the_box_grows():
    """The spec gives 80 and 60 GB a terabyte and leaves the enclosures open.
    An enclosure's twelve bays hold twelve hard drives and the server's two
    cache slots are full, so the cache stays at 5.76 TB."""
    assert cache_tb(BASE) == 1.92 and cache_tb(FULL_SERVER) == pytest.approx(5.76)
    assert cache_gb_per_tb(BASE, 24) == pytest.approx(80)
    assert [round(cache_gb_per_tb(_with(n), MAX_USABLE_TB[n]), 1) for n in range(4)] == [60, 40, 30, 22.5]


def test_the_smaller_build_is_thirteen_drives_not_fourteen():
    """The spec calls it '14 drives'. Slots 0 to 13 are the populated range
    and slot 3 in it is a filler."""
    fill = slot_fill(BASE)
    assert len(fill) == 24 and fill[3] == "filler"
    assert sum(s != "filler" for s in fill) == 13
    assert fill[14:] == ["filler"] * 10
    assert "filler" not in slot_fill(FULL_SERVER)


def test_the_hard_drives_add_up_to_dells_twenty():
    assert SLOT_ROLES.count("internal") + SLOT_ROLES.count("customer") == 20
    assert SLOT_ROLES.count("customer") == 8 + 10


def test_nothing_past_24_without_the_cache():
    for n in range(8, 19):
        f = Fitted(n, False, 0)
        assert allowed_tb(f) == 24
        assert idle_hdds(f) == n - 8
    assert allowed_tb(Fitted(8, True, 0)) == 24   # the SSD alone adds nothing
    assert allowed_tb(FULL_SERVER) == 96
    assert idle_hdds(FULL_SERVER) == 0


# --- negative cases: each counter goes positive when its rule is broken ---------


def test_the_licence_counter_counts_a_licence_ahead_of_the_hardware():
    assert licensed_above_fitted_tb(BASE, 24) == 0
    assert licensed_above_fitted_tb(BASE, 36) == 12
    assert licensed_above_fitted_tb(FULL_SERVER, 108) == 12
    # Enough cache and not enough drives: only this counter moves.
    assert licensed_above_fitted_tb(Fitted(8, True, 0), 96) == 72
    assert capacity_above_cache_tb(Fitted(8, True, 0), 96) == 0


def test_the_cache_counter_counts_capacity_ahead_of_the_cache():
    no_cache = Fitted(18, False, 0)
    assert capacity_above_cache_tb(no_cache, 24) == 0
    assert capacity_above_cache_tb(no_cache, 36) == 12
    assert capacity_above_cache_tb(no_cache, 96) == 72
    assert capacity_above_cache_tb(FULL_SERVER, 96) == 0


@pytest.mark.parametrize("tb", range(1, 257))
def test_the_least_hardware_for_any_size(tb):
    """Whatever is wanted, the hardware named allows its licence, and the
    next smaller build does not."""
    rung = rung_for(tb)
    f = hardware_for(tb)
    assert tb <= rung <= allowed_tb(f)
    assert hardware_for(rung) == f
    if f == BASE:
        return
    smaller = BASE if f.enclosures == 0 else Fitted(18, True, f.enclosures - 1)
    assert allowed_tb(smaller) < tb
    assert f.second_cache


def test_sizes_outside_the_range_are_refused():
    for tb in (0, -1, 257):
        with pytest.raises(ValueError):
            hardware_for(tb)


def test_steps_between_builds():
    assert steps_between(24, 96) == (36, 48, 60, 72, 84, 96)
    assert steps_between(192, 256) == (204, 216, 228, 240, 256)
    assert steps_between(96, 96) == ()


def test_the_served_ladder_is_the_rule_applied():
    assert [r.tb for r in ARITHMETIC.ladder] == list(LADDER)
    for r in ARITHMETIC.ladder:
        assert r.slot_three == (r.tb > 24)
        assert r.enclosures == sum(r.tb > most for most in MAX_USABLE_TB[:3])
    assert ARITHMETIC.ui_installed_two_enclosures_tb - MAX_USABLE_TB[2] == 12


def test_every_constant_names_where_it_was_read():
    """Each constant sits under a ``#:`` comment that names a source and the
    day it was read; the ones that were not re-read say so."""
    src = inspect.getsource(capacity)
    for name in ("SERVER_SLOTS", "SERVER_HDD_TB", "INTERNAL_HDDS", "CACHE_BASE_TB", "CACHE_RULE_TB",
                 "ENCLOSURE_HDDS", "DEFAULT_LICENCE_TB", "LICENCE_STEP_TB", "MAX_USABLE_TB",
                 "BASE_USABLE_TB", "CLOUD_PER_ACTIVE"):
        at = src.index(f"\n{name} = ")
        group = src[max(0, at - 450):at]
        assert "#: " in group and "2026-12-19" in group, name
    assert "GUIDE_515, not re-read" in src
