"""Trace invariants, and the one idea: size moves capacity and nothing else."""

from __future__ import annotations

import itertools

import pytest

from app import engine, product
from app.anatomy import ANATOMY
from app.engine import (
    OUTGROW_ID,
    ROOM_ID,
    SCENARIOS,
    STORY_ID,
    ceiling_gbs,
    evaluate,
    growth,
    judge,
    simulate,
)
from app.leveling import LEVELS, leveled
from app.models import BoardRequest
from app.product import CPUS, MODULE_BY_GB, SLOTS
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

PHASES = {
    STORY_ID: ["one-module", "half-the-channels", "twelve-small", "twelve-default", "twelve-dense",
               "twelve-largest", "cores-share", "beside-the-successor"],
    OUTGROW_ID: ["bought-full", "no-slot-left", "all-twelve-out", "refilled"],
    ROOM_ID: ["bought-half", "runs-at-half", "six-more"],
}


@pytest.mark.parametrize("scenario", PHASES)
def test_trace_invariants(scenario):
    assert_trace_invariants(simulate(scenario), TraceProfile(phases=PHASES[scenario], anatomy=ANATOMY))
    assert_deterministic(lambda: simulate(scenario))


def test_every_scenario_has_a_trace():
    assert [s.id for s in SCENARIOS] == list(PHASES)
    with pytest.raises(KeyError):
        simulate("nope")


@pytest.mark.parametrize("module", [engine, product])
def test_engine_and_product_are_pure(module):
    assert_engine_is_pure(module)


def test_the_specification_table():
    """The arithmetic table of the item this twin was built from, by hand."""
    for dimms, gb, capacity, ceiling in [
        (1, 16, 16, 38.4), (6, 64, 384, 230.4), (12, 16, 192, 460.8), (12, 128, 1536, 460.8), (12, 256, 3072, 460.8),
    ]:
        assert evaluate(dimms, gb)[:2] == (capacity, ceiling)
    assert 12 * 4800 * 8 / 1000 == 460.8
    assert (round(460.8 / 16, 1), round(460.8 / 128, 1)) == (28.8, 3.6)


def test_the_ceiling_is_flat_at_twelve_for_every_module():
    assert {evaluate(SLOTS, gb)[1] for gb in MODULE_BY_GB} == {460.8}
    caps = [evaluate(SLOTS, gb)[0] for gb in sorted(MODULE_BY_GB)]
    assert caps == [192, 384, 768, 1152, 1536, 3072] and caps[-1] == product.MAX_CAPACITY_GB


def test_the_ceiling_depends_on_the_count_and_never_on_the_size():
    for n, gb in itertools.product(range(1, SLOTS + 1), MODULE_BY_GB):
        capacity, ceiling, sweep = evaluate(n, gb)
        assert capacity == n * gb and ceiling == pytest.approx(n * 38.4)
        assert sweep == pytest.approx(capacity / ceiling, abs=0.005)


@pytest.mark.parametrize("dimms,gb", [(13, 64), (-1, 64), (12, 48)])
def test_builds_the_board_cannot_hold_are_refused(dimms, gb):
    with pytest.raises(KeyError):
        evaluate(dimms, gb)


def test_the_signature_step_is_sixteen_times_the_capacity_at_the_same_ceiling():
    t = simulate()
    small, largest = t[2], t[5]
    assert largest.capacity_gb == 16 * small.capacity_gb == 3072
    assert largest.ceiling_gbs == small.ceiling_gbs == 460.8
    assert (small.sweep_seconds, largest.sweep_seconds) == (0.42, 6.67)


def test_half_the_memory_can_have_twice_the_ceiling():
    t = simulate()
    assert 2 * t[2].capacity_gb == t[1].capacity_gb and t[2].ceiling_gbs == 2 * t[1].ceiling_gbs


def test_both_growth_stories_run_from_768_to_1536_and_pay_differently():
    full, half = simulate(OUTGROW_ID), simulate(ROOM_ID)
    for t in (full, half):
        assert (t[0].capacity_gb, t[-1].capacity_gb, t[-1].ceiling_gbs) == (768, 1536, 460.8)
    assert full[0].ceiling_gbs == 2 * half[0].ceiling_gbs
    assert (full[-1].modules_removed, half[-1].modules_removed) == (12, 0)
    assert full[2].dimms == full[2].capacity_gb == 0 and full[2].sweep_seconds is None


@pytest.mark.parametrize("dimms,gb", list(itertools.product(range(1, SLOTS + 1), MODULE_BY_GB)))
def test_growth_reaches_exactly_twice_or_says_it_cannot(dimms, gb):
    g = growth(dimms, gb)
    assert g.target_gb == 2 * dimms * gb
    if not g.possible:
        assert g.modules_bought == g.modules_removed == 0
        return
    fitted = dimms - g.modules_removed + g.modules_bought
    assert fitted <= SLOTS and fitted * g.dimm_gb == g.target_gb
    assert g.modules_removed in (0, dimms)
    assert (g.modules_removed == 0) == (2 * dimms <= SLOTS)
    assert g.ceiling_gbs == ceiling_gbs(fitted)


def test_the_largest_board_cannot_grow():
    assert not growth(12, 256).possible


def test_heat_sinks_follow_the_shop_pages_240_w_line():
    small = {c.id for c in CPUS if len(judge(BoardRequest(cpu=c.id)).heatsinks) == 2}
    assert small == {"9224", "9254", "9334"}
    for c in CPUS:
        sinks = judge(BoardRequest(cpu=c.id)).heatsinks
        assert "High Performance Heatsink, V2" in sinks and (len(sinks) == 2) == (c.watts <= 240)


def test_the_twin_gives_no_ambient_or_liquid_verdict_it_did_not_read():
    v = judge(BoardRequest(cpu="9684X"))
    assert "refused" in v.thermal_note and "holds no cell" in v.thermal_note
    assert not hasattr(product, "RESTRICTIONS")


def test_modules_not_read_today_say_so():
    assert {gb: m.basis for gb, m in MODULE_BY_GB.items()} == {
        16: "read", 32: "read", 64: "read", 96: "quoted", 128: "quoted", 256: "derived"}
    assert "3,076" in MODULE_BY_GB[256].note and 12 * 256 == 3072


def test_an_uneven_board_carries_dells_warning():
    for n in range(1, SLOTS + 1):
        v = judge(BoardRequest(dimms=n))
        assert v.balanced == (n == 12) == (not v.balance_note)


@pytest.mark.parametrize("scenario", PHASES)
def test_every_step_reads_differently_at_all_five_levels(scenario):
    for s in simulate(scenario):
        assert len({leveled(s, lv).description for lv in LEVELS}) == 5, s.phase
