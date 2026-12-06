"""The durability model (DCI-008), checked five independent ways.

1. Against the closed forms where they exist (single parity exactly, dual
   parity within 1 % of the usual shortcut, single parity with the URE term
   against a form derived by hand in MODEL.md).
2. Against an exact rational solve of the same chain (``fractions``), which
   shares no code with ``absorb``.
3. Against a seeded Monte Carlo walk of the chain, which shares no algebra
   with either.
4. Against hand calculations written out in MODEL.md.
5. By property: more parity, faster rebuilds and better drives never hurt;
   the URE term never helps.
"""

from __future__ import annotations

import math
import random
from fractions import Fraction

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from app import durability as D
from app.constants import value as C
from app.engine import durability_of, simulate
from app.models import ArrayConfig, Scenario
from app.presets import ALL_FLASH, ENTRY, R6_CAPACITY, R10_PERF
from twinkit.proptest import property_settings
from twinkit.testing import assert_engine_is_pure

REL = 1e-9

# Realistic ranges: AFR 0.1 % to 10 %, repairs from one hour to a month.
LAM = st.floats(1e-7, 1.2e-5)
MU = st.floats(1 / 720.0, 1.0)
N = st.integers(4, 24)
P = st.floats(0.0, 1.0)
STRESS = st.floats(1.0, 10.0)


def exact_time(rates, start=0) -> Fraction:
    """Mean absorption time by Gauss-Jordan over the rationals: solve
    (-Q) t = 1 on the transient states. Independent of ``absorb``."""
    states = list(rates)
    idx = {s: i for i, s in enumerate(states)}
    m = len(states)
    a = [[Fraction(0)] * (m + 1) for _ in range(m)]
    for s, out in rates.items():
        i = idx[s]
        for t, r in out.items():
            r = Fraction(r)
            a[i][i] += r
            if t in idx:
                a[i][idx[t]] -= r
        a[i][m] = Fraction(1)
    for c in range(m):
        piv = next(r for r in range(c, m) if a[r][c] != 0)
        a[c], a[piv] = a[piv], a[c]
        a[c] = [x / a[c][c] for x in a[c]]
        for r in range(m):
            if r != c and a[r][c] != 0:
                a[r] = [x - a[r][c] * y for x, y in zip(a[r], a[c])]
    return a[idx[start]][m]


# --- 1. Closed forms ----------------------------------------------------------

@property_settings()
@given(N, LAM, MU)
def test_raid5_matches_the_canonical_closed_form(n, lam, mu):
    got, split = D.absorb(D.parity_chain(n, 1, lam, mu))
    assert got == pytest.approx(D.raid5_mttdl_exact(n, lam, mu), rel=REL)
    assert split == {D.LOSS_FAILURE: pytest.approx(1.0)}


@property_settings()
@given(N, LAM, MU)
def test_raid6_matches_the_birth_death_formula(n, lam, mu):
    got, _ = D.absorb(D.parity_chain(n, 2, lam, mu))
    want = D.birth_death_time([n * lam, (n - 1) * lam, (n - 2) * lam], [0.0, mu, mu])
    assert got == pytest.approx(want, rel=REL)


@property_settings()
@given(N, LAM, MU)
def test_no_ure_solver_is_within_1pct_of_the_textbook_shortcuts(n, lam, mu):
    """The acceptance check. The shortcuts drop terms of order n*lam/mu, so
    they are only claimed where rebuilds are short beside lifetimes."""
    assume(mu >= 400 * n * lam)
    r5, _ = D.absorb(D.parity_chain(n, 1, lam, mu))
    r6, _ = D.absorb(D.parity_chain(n, 2, lam, mu))
    assert r5 == pytest.approx(D.raid5_mttdl_approx(n, lam, mu), rel=0.01)
    assert r6 == pytest.approx(D.raid6_mttdl_approx(n, lam, mu), rel=0.01)


def test_the_shortcut_holds_for_every_build_this_app_ships():
    for cfg in (ArrayConfig(), ENTRY, R6_CAPACITY, ALL_FLASH):
        d = durability_of(cfg)
        lam = D.failure_rate_per_hour(d.afr_pct / 100)
        mu = 1 / d.repair_hours
        short = {"5": D.raid5_mttdl_approx, "6": D.raid6_mttdl_approx}[cfg.raid_level]
        assert d.mttdl_years_no_ure * D.HOURS_PER_YEAR == pytest.approx(
            short(d.members, lam, mu), rel=0.01), cfg.raid_level


@property_settings()
@given(N, LAM, MU, P, STRESS)
def test_raid5_with_ure_matches_the_hand_derived_form(n, lam, mu, p, stress):
    got, split = D.absorb(D.parity_chain(n, 1, lam, mu, p, stress))
    assert got == pytest.approx(D.raid5_mttdl_with_ure(n, lam, mu, p, stress), rel=REL)
    b1 = (n - 1) * lam * stress
    assert split.get(D.LOSS_URE, 0.0) == pytest.approx(mu * p / (b1 + mu * p), rel=REL, abs=1e-300)


# --- 2. Exact rational solve ---------------------------------------------------

@property_settings(60)
@given(N, st.integers(0, 3), LAM, MU, P, STRESS)
def test_parity_chain_matches_an_exact_rational_solve(n, f, lam, mu, p, stress):
    assume(f < n)
    rates = D.parity_chain(n, f, lam, mu, p, stress)
    assert D.absorb(rates)[0] == pytest.approx(float(exact_time(rates)), rel=REL)


@property_settings(60)
@given(st.integers(1, 12), LAM, MU, P, STRESS)
def test_mirror_chain_matches_an_exact_rational_solve(pairs, lam, mu, p, stress):
    rates = D.mirror_chain(pairs, lam, mu, p, stress)
    assert D.absorb(rates)[0] == pytest.approx(float(exact_time(rates)), rel=REL)


def test_absorption_probabilities_sum_to_one():
    for rates in (
        D.parity_chain(12, 2, 2e-6, 0.01, 0.3, 2.0),
        D.mirror_chain(11, 2e-6, 0.09, 0.02, 2.0),
    ):
        _, split = D.absorb(rates)
        assert set(split) == {D.LOSS_FAILURE, D.LOSS_URE}
        assert sum(split.values()) == pytest.approx(1.0, rel=1e-12)


# --- 3. Monte Carlo -------------------------------------------------------------

def walk(rates, rng) -> tuple[float, object]:
    s, t = 0, 0.0
    while s in rates:
        out = rates[s]
        total = sum(out.values())
        t += rng.expovariate(total)
        x = rng.random() * total
        for nxt, r in out.items():
            x -= r
            if x <= 0:
                break
        s = nxt
    return t, s


@pytest.mark.parametrize("rates", [
    D.parity_chain(6, 1, 0.02, 1.0, 0.25, 1.5),
    D.parity_chain(8, 2, 0.05, 1.0, 0.4, 2.0),
    D.mirror_chain(4, 0.03, 1.0, 0.1, 2.0),
])
def test_solver_agrees_with_a_seeded_random_walk(rates):
    """Rates chosen so a walk absorbs in a few hundred jumps. 20,000 walks
    put the sample mean within about 2 % of the truth (the time to loss is
    close to exponential, so its standard error is mean / sqrt(20000))."""
    rng = random.Random(8)
    runs = [walk(rates, rng) for _ in range(20_000)]
    mean = sum(t for t, _ in runs) / len(runs)
    want, split = D.absorb(rates)
    assert mean == pytest.approx(want, rel=0.03)
    ure = sum(1 for _, s in runs if s == D.LOSS_URE) / len(runs)
    assert ure == pytest.approx(split[D.LOSS_URE], abs=0.015)


# --- 4. Hand calculations (MODEL.md, "Worked examples") --------------------------

def test_inputs_by_hand():
    # 1.57 % a year: -ln(1 - 0.0157) / 8760 = 1.8064e-6 per hour.
    assert D.failure_rate_per_hour(0.0157) == pytest.approx(1.8064e-6, rel=1e-4)
    # Ten 20 TB drives are 1.6e15 bits; at 1 per 1e15, 1 - e^-1.6 = 0.798.
    assert D.ure_probability(10 * 20e12 * 8, 1e15) == pytest.approx(0.798, abs=5e-4)
    # One 2 TB drive is 1.6e13 bits: 1 - e^-0.016 = 0.01587.
    assert D.ure_probability(2e12 * 8, 1e15) == pytest.approx(0.01587, abs=1e-5)
    assert D.loss_probability(1, 100) == pytest.approx(0.00995, abs=1e-5)


def test_raid5_of_eleven_20tb_drives_by_hand():
    """lam = 1.8064e-6 /h, mu = 1/111.11 h = 9.0e-3 /h, n = 11.
    No URE: ((2n-1) lam + mu) / (n (n-1) lam^2)
          = (3.793e-5 + 9.0e-3) / (110 * 3.2631e-12) = 2.518e7 h = 2,874 years.
    With p = 0.798: (b0 + b1 + mu) / (b0 (b1 + mu p))
          = (1.987e-5 + 1.806e-5 + 9.0e-3) / (1.987e-5 * (1.806e-5 + 7.182e-3))
          = 9.0379e-3 / 1.4307e-7 = 6.317e4 h = 7.21 years."""
    d = durability_of(R6_CAPACITY.model_copy(update={"raid_level": "5"}))
    assert d.members == 11 and d.repair_hours == pytest.approx(111.11, abs=0.01)
    assert d.mttdl_years_no_ure == pytest.approx(2874, rel=2e-3)
    assert d.p_ure_per_rebuild == pytest.approx(0.798, abs=5e-4)
    assert d.mttdl_years == pytest.approx(7.21, rel=2e-3)
    assert d.dominant == "ure" and d.ure_share > 0.99
    # 1 - exp(-1/7.21) = 0.1295: about one such array in eight loses data in a year.
    assert d.p_loss_1y == pytest.approx(0.1295, abs=5e-4)


def test_one_mirror_pair_by_hand():
    """RAID 1, two drives, no URE: b0 = 2 lam, b1 = lam, d1 = mu.
    T = 1/b0 + 1/b1 + d1/(b0 b1) = (3 lam + mu) / (2 lam^2)."""
    lam, mu = 2e-6, 0.05
    got, _ = D.absorb(D.mirror_chain(1, lam, mu))
    assert got == pytest.approx((3 * lam + mu) / (2 * lam * lam), rel=REL)
    # The same thing as a 2-member, 1-tolerant parity group.
    assert got == pytest.approx(D.absorb(D.parity_chain(2, 1, lam, mu))[0], rel=REL)


# --- Limiting cases ---------------------------------------------------------------

def test_limits():
    lam, mu, n = 2e-6, 0.01, 12
    # No protection: the first failure is the loss. 1 / (n lam).
    assert D.absorb(D.parity_chain(n, 0, lam, mu))[0] == pytest.approx(1 / (n * lam), rel=REL)
    # A rebuild that always hits a URE: single parity is no protection plus
    # the time the doomed rebuild takes.
    assert D.absorb(D.parity_chain(n, 1, lam, mu, 1.0))[0] == pytest.approx(
        1 / (n * lam) + 1 / ((n - 1) * lam + mu), rel=REL)
    # No repair at all: the time for f+1 drives to fail one after another.
    assert D.absorb(D.parity_chain(n, 2, lam, 0.0))[0] == pytest.approx(
        1 / (n * lam) + 1 / ((n - 1) * lam) + 1 / ((n - 2) * lam), rel=REL)
    # Drives that never fail never lose data.
    assert D.group_durability(raid_level="6", members=n, drive_tb=2, afr=0.0,
                              bits_per_error=1e15, repair_hours=10) is None
    assert D.ure_probability(1e15, math.inf) == 0.0
    assert D.ure_probability(1e30, 1e15) == pytest.approx(1.0)
    assert D.loss_probability(5, math.inf) == 0.0


def test_the_solver_is_exact_where_a_float_linear_solve_is_not_needed():
    """Rates eight orders of magnitude apart and an answer near 1e20 hours:
    still equal to the rational solve to nine digits."""
    rates = D.parity_chain(24, 3, 1e-7, 1.0)
    assert D.absorb(rates)[0] == pytest.approx(float(exact_time(rates)), rel=REL)


# --- 5. Properties -----------------------------------------------------------------

@property_settings()
@given(N, st.integers(1, 2), LAM, MU, STRESS, st.floats(1.01, 20.0))
def test_faster_rebuilds_raise_mttdl_when_there_is_no_ure_term(n, f, lam, mu, stress, k):
    slow, _ = D.absorb(D.parity_chain(n, f, lam, mu, 0.0, stress))
    fast, _ = D.absorb(D.parity_chain(n, f, lam, mu * k, 0.0, stress))
    assert fast > slow


@property_settings()
@given(N, LAM, MU, P, STRESS, st.floats(1.01, 20.0))
def test_faster_rebuilds_never_raise_the_chance_one_failure_ends_in_loss(n, lam, mu, p, stress, k):
    """With the URE term MTTDL is not monotonic in rebuild speed (see the
    next test), but the quantity a buyer means is: of the times a drive
    fails, how often is data lost before redundancy is back?"""
    def loss_per_failure(m):
        b1 = (n - 1) * lam * stress
        return (b1 + m * p) / (b1 + m)
    assert loss_per_failure(mu * k) <= loss_per_failure(mu) + 1e-15


def test_mttdl_can_fall_with_a_faster_rebuild_when_ure_dominates():
    """A documented artefact, pinned so nobody 'fixes' the solver for it.
    MTTDL counts the hours a doomed rebuild runs as hours without loss, so
    when most unprotected rebuilds fail on a URE anyway, a slower rebuild
    merely postpones the loss. The turning point for single parity is
    p = b1 / (b0 + b1), a little under one half (MODEL.md)."""
    n, lam = 11, 1.8e-6
    turn = (n - 1) / (2 * n - 1)
    for p, sign in ((turn + 0.1, -1), (turn - 0.1, +1)):
        slow = D.raid5_mttdl_with_ure(n, lam, 0.009, p)
        fast = D.raid5_mttdl_with_ure(n, lam, 0.018, p)
        assert (fast - slow) * sign > 0


@property_settings()
@given(N, st.integers(1, 2), LAM, MU, P, STRESS, st.floats(1.01, 20.0))
def test_lower_afr_raises_mttdl(n, f, lam, mu, p, stress, k):
    worse, _ = D.absorb(D.parity_chain(n, f, lam, mu, p, stress))
    better, _ = D.absorb(D.parity_chain(n, f, lam / k, mu, p, stress))
    assert better > worse


@property_settings()
@given(N, st.integers(0, 2), LAM, MU, P, STRESS)
def test_more_parity_raises_mttdl(n, f, lam, mu, p, stress):
    less, _ = D.absorb(D.parity_chain(n, f, lam, mu, p, stress))
    more, _ = D.absorb(D.parity_chain(n, f + 1, lam, mu, p, stress))
    assert more > less


@property_settings()
@given(N, st.integers(1, 2), LAM, MU, P, STRESS)
def test_the_ure_term_never_raises_mttdl(n, f, lam, mu, p, stress):
    clean, _ = D.absorb(D.parity_chain(n, f, lam, mu, 0.0, stress))
    dirty, _ = D.absorb(D.parity_chain(n, f, lam, mu, p, stress))
    assert dirty <= clean * (1 + 1e-12)


@property_settings()
@given(st.integers(1, 12), LAM, MU, P, STRESS)
def test_the_ure_term_never_raises_a_mirror_mttdl(pairs, lam, mu, p, stress):
    clean, _ = D.absorb(D.mirror_chain(pairs, lam, mu, 0.0, stress))
    dirty, _ = D.absorb(D.mirror_chain(pairs, lam, mu, p, stress))
    assert dirty <= clean * (1 + 1e-12)


@property_settings()
@given(N, st.integers(1, 2), LAM, MU, P, st.floats(1.0, 10.0), st.floats(1.01, 5.0))
def test_correlated_failures_never_raise_mttdl(n, f, lam, mu, p, stress, k):
    base, _ = D.absorb(D.parity_chain(n, f, lam, mu, p, stress))
    worse, _ = D.absorb(D.parity_chain(n, f, lam, mu, p, stress * k))
    assert worse <= base * (1 + 1e-12)


# --- The lesson the spec asks for ---------------------------------------------------

def test_raid5_with_large_drives_is_dominated_by_the_ure_term():
    big = durability_of(R6_CAPACITY.model_copy(update={"raid_level": "5"}))
    assert big.dominant == "ure"
    assert big.mttdl_years_no_ure / big.mttdl_years > 100
    # Drive size is what does it: the chance grows with the bits read.
    small = durability_of(R6_CAPACITY.model_copy(update={"raid_level": "5", "drive_tb": 2}))
    assert small.p_ure_per_rebuild < 0.2 < 0.7 < big.p_ure_per_rebuild


def test_raid6_beats_raid5_beats_nothing_on_the_same_drives():
    d = durability_of(R6_CAPACITY)
    by = {o.raid_level: o for o in d.alternatives}
    assert by["6"].mttdl_years > 100 * by["5"].mttdl_years
    assert by["6"].usable_tb < by["5"].usable_tb
    assert by["6"].mttdl_years == d.mttdl_years


def test_no_hot_spare_costs_durability():
    with_spare = durability_of(ArrayConfig(raid_level="6", drive_count=24, spares=1))
    without = durability_of(ArrayConfig(raid_level="6", drive_count=23, spares=0))
    assert with_spare.members == without.members == 23
    assert without.waits_for_drive and not with_spare.waits_for_drive
    assert without.repair_hours == pytest.approx(
        with_spare.repair_hours + C("replacement_delay_h"))
    assert without.mttdl_years_no_ure < with_spare.mttdl_years_no_ure


# --- Wiring ---------------------------------------------------------------------------

def test_summary_carries_durability_and_it_is_a_property_of_the_build():
    a = simulate(Scenario(duration_min=30))[2].durability
    b = simulate(Scenario(duration_min=600, tick_minutes=5))[2].durability
    assert a is not None and a == b == durability_of(ArrayConfig())
    assert a.p_loss_1y == pytest.approx(D.loss_probability(1, a.mttdl_years))
    assert a.p_loss_5y_no_ure == pytest.approx(D.loss_probability(5, a.mttdl_years_no_ure))
    assert a.mttdl_years <= a.mttdl_years_no_ure
    assert a.mttdl_years_correlated <= a.mttdl_years
    assert a.dominant_text and "—" not in a.dominant_text


def test_every_preset_and_every_odd_build_gets_an_answer_or_none():
    for cfg in (ENTRY, R10_PERF, R6_CAPACITY, ALL_FLASH):
        d = durability_of(cfg)
        assert d is not None and 0 < d.mttdl_years <= d.mttdl_years_no_ure
        assert {o.raid_level for o in d.alternatives} >= {cfg.raid_level}
    # An odd mirror count or a group too small for its level: no figure.
    assert durability_of(ArrayConfig(model="ME5012", raid_level="10", drive_count=3, spares=0)) is None
    assert durability_of(ArrayConfig(model="ME5012", raid_level="6", drive_count=3, spares=0)) is None


def test_ssd_uses_its_own_constants():
    d = durability_of(ALL_FLASH)
    assert d.afr_pct == C("ssd_afr_pct") and d.bits_per_error == C("ssd_ure_bits")


def test_durability_module_is_pure():
    assert_engine_is_pure(D)
    src = open(D.__file__, encoding="utf-8").read()
    assert "import random" not in src and "import fractions" not in src
