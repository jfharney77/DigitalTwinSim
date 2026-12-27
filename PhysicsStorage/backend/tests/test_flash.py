"""Unit tests for ``app.flash`` (DCI-023): the closed form, its limits, the
solver's convergence, and hand calculations that do not go through the code
under test. The engine-level invariants are in ``test_flash_engine.py``; the
simulation check is in ``test_gc_sim.py``.
"""

from __future__ import annotations

import math

import pytest

import app.flash as flash_module
from app.flash import (
    ceiling_factor,
    clamp_alpha,
    endurance,
    host_write_tb_day,
    live_fraction,
    newton_iterations,
    protection_write_multiplier,
    rated_wa,
    victim_valid_fraction,
    wa_fifo,
    write_cost_factor,
)
from twinkit.testing import assert_engine_is_pure

LO, HI = 0.05, 0.98
GRID = [LO + i * (HI - LO) / 2000 for i in range(2001)]


def _bisect_x(alpha: float) -> float:
    """The non-trivial root of x = exp(-(1-x)/alpha) by bisection: slow,
    obviously right, and sharing no code with the Newton solve. f < 0 at 0
    and f > 0 at the maximum of f, x_m = 1 + alpha ln alpha."""
    f = lambda x: x - math.exp(-(1.0 - x) / alpha)  # noqa: E731
    lo, hi = 0.0, 1.0 + alpha * math.log(alpha)
    assert f(lo) < 0 < f(hi)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _lambert_w0(y: float) -> float:
    """Principal branch of Lambert W on (-1/e, 0), by Halley's iteration."""
    w = 0.0 if y > -0.25 else -0.5
    for _ in range(100):
        e = math.exp(w)
        f = w * e - y
        w -= f / (e * (w + 1.0) - (w + 2.0) * f / (2.0 * w + 2.0))
    return w


def test_the_fixed_point_is_satisfied_and_is_not_the_trivial_root():
    for a in GRID:
        x = victim_valid_fraction(a)
        assert 0.0 <= x < 1.0
        assert abs(x - math.exp(-(1.0 - x) / a)) < 1e-12
        # The trivial root is x = 1. The real one sits below the maximum of
        # f, which is itself below 1 for every alpha < 1.
        assert x < 1.0 + a * math.log(a) + 1e-12
        assert 1.0 - x > 0.03, "the solve collapsed onto x = 1"


def test_newton_agrees_with_bisection_over_the_whole_clamp_range():
    for a in GRID[::20]:
        assert abs(victim_valid_fraction(a) - _bisect_x(a)) < 1e-12


def test_newton_agrees_with_the_lambert_w_closed_form():
    """x = -alpha W0(-(1/alpha) e^(-1/alpha))."""
    for a in (0.2, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95, 0.98):
        x = -a * _lambert_w0(-(1.0 / a) * math.exp(-1.0 / a))
        assert abs(victim_valid_fraction(a) - x) < 1e-10


def test_newton_converges_quickly_everywhere_in_the_clamp_range():
    worst = max(newton_iterations(a) for a in GRID)
    assert worst <= 12, worst
    assert newton_iterations(0.98) <= 12
    # And it still converges, to the right root, well outside the clamp.
    for a in (0.99, 0.999, 0.9999):
        x = victim_valid_fraction(a, 0.0001, 0.9999)
        assert x < 1.0 and abs(x - math.exp(-(1.0 - x) / a)) < 1e-12


def test_newton_climbs_monotonically_from_zero():
    """The argument for why the solve cannot reach x = 1: started at 0 on a
    concave f, every iterate is below the root and above the last."""
    for a in (0.1, 0.5, 0.9, 0.98):
        x, seen = 0.0, [0.0]
        for _ in range(60):
            e = math.exp(-(1.0 - x) / a)
            x -= (x - e) / (1.0 - e / a)
            seen.append(x)
        root = _bisect_x(a)
        assert all(b >= a_ - 1e-15 for a_, b in zip(seen, seen[1:]))
        assert all(s <= root + 1e-12 for s in seen)


def test_spec_table_values():
    """The spec's section 2 table, recomputed (alpha, x, WA)."""
    table = [(0.50, 0.203, 1.26), (0.60, 0.324, 1.48), (0.70, 0.467, 1.88),
             (0.80, 0.629, 2.69), (0.85, 0.716, 3.52), (0.90, 0.807, 5.18),
             (0.95, 0.902, 10.17)]
    for a, x, wa in table:
        assert abs(victim_valid_fraction(a) - x) < 0.0006
        assert abs(wa_fifo(a) - wa) < 0.006


def test_published_lru_table():
    """Desnoyers, 'Analytic Modeling of SSD Write Performance' (SYSTOR 2012),
    Table 1: write amplification under LRU (FIFO) cleaning by spare factor
    Sf = 1 - alpha, from his Equation 4. Read 2026-12-05."""
    for sf, published in ((0.03, 16.837), (0.07, 7.318), (0.11, 4.725),
                          (0.17, 3.129), (0.23, 2.371)):
        assert abs(wa_fifo(1.0 - sf, 0.0001, 0.9999) - published) < 0.0006


def test_wa_is_at_least_one_continuous_and_increasing():
    was = [wa_fifo(a) for a in GRID]
    assert all(w >= 1.0 for w in was)
    assert all(b > a for a, b in zip(was, was[1:])), "strictly increasing on the clamp range"
    # Continuity: the solver has no jump. dWA/dalpha peaks at the top clamp
    # (about 1000 per unit alpha), so a step of 4.65e-4 moves WA by under 0.6.
    assert max(b - a for a, b in zip(was, was[1:])) < 0.6
    assert max(b - a for a, b in zip(was[:1000], was[1:1001])) < 0.002


def test_limits():
    assert wa_fifo(0.0) == wa_fifo(LO) == wa_fifo(-3.0)
    assert 1.0 <= wa_fifo(LO) < 1.0 + 3e-9, "WA tends to 1 as the log empties"
    assert wa_fifo(1.0) == wa_fifo(HI) == wa_fifo(7.0)
    assert 25.0 < wa_fifo(HI) < 25.3, "and is bounded by the clamp"
    assert clamp_alpha(0.5, LO, HI) == 0.5
    # First-order behaviour near empty: x ~ e^(-1/alpha), so WA - 1 ~ e^(-1/alpha).
    assert abs((wa_fifo(0.1) - 1.0) / math.exp(-10.0) - 1.0) < 1e-3


def test_the_common_approximation_is_what_the_spec_says_it_is():
    """(1 + rho)/(2 rho) with rho = (1 - alpha)/alpha: close when full, too
    optimistic when not. The twin does not use it."""
    approx = lambda a: (1 + (1 - a) / a) / (2 * (1 - a) / a)  # noqa: E731
    assert abs(approx(0.5) - 1.0) < 1e-12 and wa_fifo(0.5) > 1.25
    assert abs(approx(0.8) - 2.5) < 1e-9 and abs(wa_fifo(0.8) - 2.69) < 0.01
    assert abs(approx(0.95) - 10.0) < 1e-9 and abs(wa_fifo(0.95) - 10.17) < 0.01


def test_live_fraction_and_the_spec_section_five_numbers():
    """With 10% spare: used % -> alpha -> WA, and the ceiling of a 70/30 mix."""
    o = 0.10
    assert live_fraction(50, o) == pytest.approx(0.5 / 1.1)
    ref = wa_fifo(live_fraction(50, o))
    assert ref == pytest.approx(1.19, abs=0.006)
    for used, wa in ((70, 1.60), (80, 2.04), (90, 2.94), (95, 3.85)):
        assert wa_fifo(live_fraction(used, o)) == pytest.approx(wa, abs=0.006)
    cf = lambda used: ceiling_factor(0.3, write_cost_factor(wa_fifo(live_fraction(used, o)), ref))  # noqa: E731
    assert cf(70) == pytest.approx(0.91, abs=0.005)
    assert cf(95) == pytest.approx(0.60, abs=0.005)
    # A preset at rho 0.6 half full is at rho 1.0 at 95% used.
    assert 0.6 / cf(95) == pytest.approx(1.0, abs=0.01)


def test_ceiling_is_exactly_the_reference_at_the_reference_fill():
    for o in (0.0, 0.07, 0.10, 0.28, 0.5):
        ref = wa_fifo(live_fraction(50, o))
        g = write_cost_factor(wa_fifo(live_fraction(50, o)), ref)
        assert g == 1.0
        for w in (0.0, 0.05, 0.1, 0.3, 1 / 3, 0.7, 1.0):
            assert ceiling_factor(w, g) == 1.0


def test_a_pure_read_mix_ignores_fill_and_a_pure_write_mix_pays_in_full():
    for g in (0.5, 1.0, 2.0, 4.79):
        assert ceiling_factor(0.0, g) == 1.0
        assert ceiling_factor(1.0, g) == pytest.approx(1.0 / g)
    # Monotone: more writes, or dearer writes, never raise the ceiling (g > 1).
    assert ceiling_factor(0.3, 2.0) > ceiling_factor(0.5, 2.0) > ceiling_factor(0.5, 3.0)


def test_ceiling_factor_hand_calculation():
    # 70% reads at cost 1, 30% writes at cost 3.25: 0.7 + 0.975 = 1.675 units
    # per I/O, so the ceiling is 1/1.675 = 0.597 of the reference.
    assert ceiling_factor(0.3, 3.25) == pytest.approx(0.5970149, abs=1e-6)


def test_protection_write_multiplier():
    assert protection_write_multiplier(0.5) == 2.0              # mirror
    assert protection_write_multiplier(0.2) == pytest.approx(10 / 8)   # 8+2
    assert protection_write_multiplier(0.25) == pytest.approx(8 / 6)   # 6+2
    assert protection_write_multiplier(0.125) == pytest.approx(8 / 7)  # 7+1


def test_host_write_rate_hand_calculation():
    # 30,000 writes/s of 8 KiB: 30000 * 8192 B = 245.76 MB/s
    # = 245.76e6 * 86400 / 1e12 = 21.233664 TB/day.
    assert host_write_tb_day(100.0, 0.3, 8) == pytest.approx(21.233664, rel=1e-12)
    assert host_write_tb_day(0.0, 0.3, 8) == 0.0
    assert host_write_tb_day(100.0, 0.0, 8) == 0.0


def test_endurance_identity_and_hand_calculation():
    """The spec's section 6 example with its own inputs (150 TB of physical
    flash, m = 1.125, r = 1, 20 TB/day, 3000 cycles)."""
    for wa, cycles, years in ((1.5969, 0.2395, 34.3), (3.8502, 0.5775, 14.2)):
        e = endurance(20.0, protection_multiplier=1.125, wa=wa, reduction_ratio=1.0,
                      physical_flash_tb=150.0, pe_cycles=3000)
        assert e.flash_tb_day == 20.0 * 1.125 * wa / 1.0
        assert e.cycles_per_day == pytest.approx(cycles, abs=1e-4)
        assert e.years_to_rated_wear == pytest.approx(years, abs=0.05)
        assert e.wear_pct_per_year == pytest.approx(100.0 / e.years_to_rated_wear)
    # Same workload, same drives, 70% -> 95% used: under half the life.
    assert 14.2 / 34.3 < 0.5


def test_endurance_scales_the_way_the_identity_says():
    base = dict(protection_multiplier=1.25, wa=2.0, reduction_ratio=3.0,
                physical_flash_tb=400.0, pe_cycles=3000)
    e = endurance(60.0, **base)
    assert e.flash_tb_day == pytest.approx(60 * 1.25 * 2 / 3)
    assert e.cycles_per_day == pytest.approx(50 / 400)
    assert e.years_to_rated_wear == pytest.approx(3000 / (365 * 0.125))
    # Twice the WA, half the life; twice the reduction, twice the life.
    assert endurance(60.0, **{**base, "wa": 4.0}).years_to_rated_wear == pytest.approx(
        e.years_to_rated_wear / 2)
    assert endurance(60.0, **{**base, "reduction_ratio": 6.0}).years_to_rated_wear == pytest.approx(
        e.years_to_rated_wear * 2)
    idle = endurance(0.0, **base)
    assert idle.flash_tb_day == 0 and idle.wear_pct_per_year == 0
    assert idle.years_to_rated_wear is None, "no writes, no wear-out date"


def test_the_drive_rating_cross_check():
    # 1 drive write a day for 5 years is 1825 capacities written. 3000 cycles
    # on 1.1 capacities of flash is 3300 capacities of programs: WA 1.81.
    assert rated_wa(1.0, 5.0, 3000, 0.10) == pytest.approx(3300 / 1825)
    # And the identity the spec states: DWPD * 365 * Y = PE * (1 + o) / WA.
    wa = rated_wa(3.0, 5.0, 10000, 0.28)
    assert 3.0 * 365 * 5.0 == pytest.approx(10000 * 1.28 / wa)


def test_flash_module_is_pure():
    assert_engine_is_pure(flash_module)
