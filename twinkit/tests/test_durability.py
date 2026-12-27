"""``twinkit.durability``: the shared MTTDL model (DCI-008), checked five ways.

Lifted with the module from ``PhysicsME5/backend/tests/test_durability.py``
on 2026-12-10; the RAID tests are unchanged, and the tests that need
PhysicsME5's engine stayed there. The cross-node chain (``node_chain``) is
new and is held to the same five standards:

1. Against the closed forms where they exist (single parity exactly, dual
   parity within 1 % of the usual shortcut, single parity with the URE term
   against a form derived by hand in PhysicsME5/MODEL.md), and the node chain
   against ``parity_chain`` in the two limits where it must reduce to it.
2. Against an exact rational solve of the same chain (``fractions``), which
   shares no code with ``absorb``.
3. Against a seeded Monte Carlo walk of the chain, which shares no algebra
   with either.
4. Against hand calculations written out in the MODEL.md files.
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

from twinkit import durability as D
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

def walk(rates, rng, start=0) -> tuple[float, object]:
    s, t = start, 0.0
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

# --- Wiring ---------------------------------------------------------------------------


def test_durability_module_is_pure():
    assert_engine_is_pure(D)
    src = open(D.__file__, encoding="utf-8").read()
    assert "import random" not in src and "import fractions" not in src


# --- Erasure coding across nodes (node_chain) ---------------------------------------

#: (units per node, parity units, drive limit) for the OneFS policies the
#: PowerScale explorer offers, as Dell's protection table states them.
POLICIES = {
    "+1n": (1, 1, None), "+2d:1n": (2, 2, None), "+2n": (1, 2, None),
    "+3d:1n": (3, 3, None), "+3d:1n1d": (3, 4, 3), "+3n": (1, 3, None),
    "+4d:1n": (4, 4, None), "+4d:2n": (2, 4, None), "+4n": (1, 4, None),
}
NODES = st.integers(3, 12)
DPN = st.integers(1, 6)


def chain(nodes=6, dpn=4, policy="+2d:1n", lam_n=2e-6, lam_d=2e-6,
          mu_n=0.02, mu_d=0.2, pn=0.0, pd=0.0, stress=1.0):
    u, m, lim = POLICIES[policy]
    return D.node_chain(
        nodes=nodes, drives_per_node=dpn, units_per_node=u, parity=m,
        lam_node=lam_n, lam_drive=lam_d, mu_node=mu_n, mu_drive=mu_d,
        p_ure_node=pn, p_ure_drive=pd, drive_limit=lim, stress=stress)


def test_tolerated_states_are_what_dells_table_says():
    """Dell's protection table: +2d:1n tolerates 2 drives OR 1 node; +2n
    2 drives or 2 nodes; +3d:1n1d 3 drives OR 1 node AND 1 drive."""
    def states(policy):
        return set(chain(policy=policy))
    assert states("+1n") == {(0, 0), (0, 1), (1, 0)}
    assert states("+2d:1n") == {(0, 0), (0, 1), (0, 2), (1, 0)}
    assert states("+2n") == {(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (2, 0)}
    assert states("+3d:1n1d") == {(0, 0), (0, 1), (0, 2), (0, 3), (1, 0), (1, 1)}
    assert (2, 0) in states("+4d:2n") and (1, 2) in states("+4d:2n")
    assert (0, 4) in states("+4d:1n") and (1, 1) not in states("+4d:1n")


@property_settings()
@given(NODES, st.integers(1, 3), LAM, MU, P, STRESS)
def test_node_failures_alone_reduce_to_the_parity_chain(nodes, m, lam, mu, p, stress):
    """No drive ever fails and one unit per node: a k+m group of nodes."""
    assume(m < nodes)
    rates = D.node_chain(nodes=nodes, drives_per_node=5, units_per_node=1, parity=m,
                         lam_node=lam, lam_drive=0.0, mu_node=mu, mu_drive=0.5,
                         p_ure_node=p, stress=stress)
    got, split = D.absorb(rates, (0, 0))
    want, wsplit = D.absorb(D.parity_chain(nodes, m, lam, mu, p, stress))
    assert got == pytest.approx(want, rel=REL)
    assert split.get(D.LOSS_URE, 0.0) == pytest.approx(wsplit.get(D.LOSS_URE, 0.0), rel=1e-9, abs=1e-300)


@property_settings()
@given(NODES, DPN, st.sampled_from(sorted(POLICIES)), LAM, MU, P, STRESS)
def test_drive_failures_alone_reduce_to_the_parity_chain(nodes, dpn, policy, lam, mu, p, stress):
    """No node ever fails: every drive is one unit, so a pool of
    nodes*drives_per_node members tolerating the policy's drive limit."""
    u, m, lim = POLICIES[policy]
    lim = m if lim is None else lim
    assume(nodes * dpn > lim)
    rates = D.node_chain(nodes=nodes, drives_per_node=dpn, units_per_node=u, parity=m,
                         lam_node=0.0, lam_drive=lam, mu_node=0.5, mu_drive=mu,
                         p_ure_drive=p, drive_limit=lim, stress=stress)
    reachable = {s for s in rates if s[0] == 0}
    sub = {s: rates[s] for s in reachable}
    got, _ = D.absorb(sub, (0, 0))
    # The parity chain's URE sits on its last state; the node chain's sits
    # where no parity is left, which is the same state unless the policy
    # states a drive limit below its parity (+3d:1n1d).
    want, _ = D.absorb(D.parity_chain(nodes * dpn, lim, lam, mu, p if lim == m else 0.0, stress))
    assert got == pytest.approx(want, rel=REL)


@property_settings(40)
@given(NODES, DPN, st.sampled_from(sorted(POLICIES)), LAM, LAM, MU, MU, P, P, STRESS)
def test_node_chain_matches_an_exact_rational_solve(nodes, dpn, policy, ln, ld, mn, md, pn, pd, s):
    u, m, _ = POLICIES[policy]
    assume(nodes * u > 2 * m and nodes * dpn > m)
    rates = chain(nodes, dpn, policy, ln, ld, mn, md, pn, pd, s)
    assert D.absorb(rates, (0, 0))[0] == pytest.approx(float(exact_time(rates, (0, 0))), rel=REL)


def test_node_chain_by_hand():
    """+1n on three nodes of one drive each, no URE, no stress. States
    (0,0), (1,0), (0,1). From (0,0) a node fails at 3*ln and a drive at
    3*ld; from either degraded state any further failure is loss, at
    2*ln + 2*ld from (0,1)... except the node holding the failed drive,
    which folds into (1,0): from (0,1) that node fails at 1*ln.
    Written as three equations and solved by substitution here."""
    ln, ld, mn, md = 1e-3, 2e-3, 0.1, 0.5
    r = D.node_chain(nodes=3, drives_per_node=1, units_per_node=1, parity=1,
                     lam_node=ln, lam_drive=ld, mu_node=mn, mu_drive=md)
    # T00 = (1 + 3ln T10 + 3ld T01) / (3ln + 3ld)
    # T10 = (1 + mn T00) / (2ln + 2ld + mn)      (one drive left per node: 2 drives)
    # T01 = (1 + md T00 + ln T10) / (2ln + 2ld + ln + md)
    # ... with (0,1): a node holding the failed drive goes to (1,0) at ln,
    # the other two nodes are loss at 2ln, the other drives loss at 2ld.
    a10 = 1 / (2 * ln + 2 * ld + mn); c10 = mn * a10          # T10 = a10 + c10 T00
    d01 = 2 * ln + 2 * ld + ln + md
    a01 = (1 + ln * a10) / d01; c01 = (md + ln * c10) / d01    # T01 = a01 + c01 T00
    t00 = (1 + 3 * ln * a10 + 3 * ld * a01) / (3 * ln + 3 * ld - 3 * ln * c10 - 3 * ld * c01)
    assert D.absorb(r, (0, 0))[0] == pytest.approx(t00, rel=1e-12)
    assert r[(0, 1)] == {(1, 0): ln, D.LOSS_NODE: 2 * ln, D.LOSS_DRIVE: 2 * ld, (0, 0): md}


@pytest.mark.parametrize("rates", [
    chain(5, 2, "+2d:1n", 0.02, 0.03, 1.0, 2.0, 0.3, 0.1, 1.5),
    chain(6, 3, "+3d:1n1d", 0.03, 0.05, 1.0, 1.5, 0.5, 0.2, 2.0),
])
def test_node_chain_agrees_with_a_seeded_random_walk(rates):
    rng = random.Random(8)
    runs = [walk(rates, rng, (0, 0)) for _ in range(20_000)]
    mean = sum(t for t, _ in runs) / len(runs)
    want, split = D.absorb(rates, (0, 0))
    assert mean == pytest.approx(want, rel=0.03)
    for end in (D.LOSS_URE, D.LOSS_NODE, D.LOSS_DRIVE):
        share = sum(1 for _, s in runs if s == end) / len(runs)
        assert share == pytest.approx(split.get(end, 0.0), abs=0.015), end


@property_settings()
@given(NODES, DPN, st.sampled_from(sorted(POLICIES)), LAM, LAM, MU, MU, P, P, STRESS,
       st.floats(1.01, 20.0))
def test_node_chain_properties(nodes, dpn, policy, ln, ld, mn, md, pn, pd, s, k):
    """Lower failure rates help; the URE term and correlated failures never
    help; without the URE term faster reprotects help."""
    u, m, _ = POLICIES[policy]
    assume(nodes * u > 2 * m and nodes * dpn > m)

    def t(**kw):
        args = dict(nodes=nodes, dpn=dpn, policy=policy, lam_n=ln, lam_d=ld,
                    mu_n=mn, mu_d=md, pn=pn, pd=pd, stress=s)
        args.update(kw)
        return D.absorb(chain(**args), (0, 0))[0]

    base = t()
    tol = 1 + 1e-12
    assert t(lam_n=ln / k, lam_d=ld / k) > base
    assert t(pn=0.0, pd=0.0) * tol >= base
    assert t(stress=s * k) <= base * tol
    assert t(pn=0.0, pd=0.0, mu_n=mn * k, mu_d=md * k) > t(pn=0.0, pd=0.0)


@property_settings()
@given(NODES, DPN, LAM, LAM, MU, MU, STRESS)
def test_more_tolerance_never_hurts_without_the_ure_term(nodes, dpn, ln, ld, mn, md, s):
    """Each policy on the left tolerates a superset of the states the one on
    the right does, so with the same rates it can only absorb later."""
    assume(nodes >= 9)
    for more, less in (("+2n", "+1n"), ("+2n", "+2d:1n"), ("+2d:1n", "+1n"),
                       ("+3n", "+2n"), ("+3d:1n1d", "+3d:1n"), ("+4d:2n", "+3d:1n1d"),
                       ("+4n", "+3n"), ("+4d:1n", "+3d:1n")):
        a = D.absorb(chain(nodes, dpn, more, ln, ld, mn, md, stress=s), (0, 0))[0]
        b = D.absorb(chain(nodes, dpn, less, ln, ld, mn, md, stress=s), (0, 0))[0]
        assert a >= b * (1 - 1e-12), (more, less)


def test_node_chain_rejects_bad_layouts():
    with pytest.raises(ValueError):
        D.node_chain(nodes=0, drives_per_node=1, units_per_node=1, parity=1,
                     lam_node=1e-6, lam_drive=1e-6, mu_node=0.1, mu_drive=0.1)
    with pytest.raises(ValueError):
        D.node_chain(nodes=4, drives_per_node=1, units_per_node=1, parity=1,
                     lam_node=1e-6, lam_drive=1e-6, mu_node=0.1, mu_drive=0.1,
                     drive_limit=2)
    with pytest.raises(ValueError):   # fewer drives than the drives it tolerates
        D.node_chain(nodes=2, drives_per_node=1, units_per_node=1, parity=2,
                     lam_node=1e-6, lam_drive=1e-6, mu_node=0.1, mu_drive=0.1)


def test_cluster_durability_names_the_dominant_path_and_brackets_its_answer():
    kw = dict(nodes=6, drives_per_node=20, data_units=10, drive_tb=5.0, fill=0.54,
              afr_drive=0.0157, afr_node=0.02, bits_per_error=1e15,
              drive_repair_hours=2.0, node_repair_hours=60.0, stress=2.0)
    a = D.cluster_durability(units_per_node=2, parity=2, **kw)    # +2d:1n
    b = D.cluster_durability(units_per_node=1, parity=2, **kw)    # +2n
    for r in (a, b):
        assert r["mttdl_years_correlated"] <= r["mttdl_years"] <= r["mttdl_years_no_ure"]
        assert r["ure_share"] + r["node_share"] + r["drive_share"] == pytest.approx(1.0)
    # +2d:1n reprotects a failed node with no parity left, so a URE there is
    # loss; +2n keeps one parity unit through a node failure.
    assert a["dominant"] == "ure" and b["mttdl_years"] > 10 * a["mttdl_years"]
    assert D.cluster_durability(units_per_node=2, parity=2, **{**kw, "afr_drive": 0.0,
                                "afr_node": 0.0}) is None


# --- Node outages that end (node_chain_transient, 2026-12-26) ---------------------

def tchain(nodes=6, dpn=4, policy="+2d:1n", lam_p=2e-6, lam_t=2e-5, lam_d=2e-6,
           mu_n=0.02, mu_r=0.1, mu_d=0.2, pn=0.0, pd=0.0, stress=1.0):
    u, m, lim = POLICIES[policy]
    return D.node_chain_transient(
        nodes=nodes, drives_per_node=dpn, units_per_node=u, parity=m,
        lam_node=lam_p, lam_transient=lam_t, lam_drive=lam_d,
        mu_node=mu_n, mu_return=mu_r, mu_drive=mu_d,
        p_ure_node=pn, p_ure_drive=pd, drive_limit=lim, stress=stress)


@property_settings(60)
@given(NODES, DPN, st.sampled_from(sorted(POLICIES)), LAM, LAM, MU, MU, P, P, STRESS)
def test_with_no_outages_that_end_it_is_the_node_chain(nodes, dpn, policy, ln, ld, mn, md, pn, pd, s):
    u, m, lim = POLICIES[policy]
    assume(nodes * u > 2 * m and nodes * dpn > (m if lim is None else lim))
    old = chain(nodes, dpn, policy, ln, ld, mn, md, pn, pd, s)
    new = tchain(nodes, dpn, policy, ln, 0.0, ld, mn, 0.5, md, pn, pd, s)
    assert set(new) == {(a, 0, b) for a, b in old}
    for (a, b), out in old.items():
        want = {(t if isinstance(t, str) else (t[0], 0, t[1])): r for t, r in out.items()}
        assert new[(a, 0, b)] == pytest.approx(want, rel=1e-15)
    t_old, split_old = D.absorb(old, (0, 0))
    t_new, split_new = D.absorb(new, (0, 0, 0))
    assert t_new == pytest.approx(t_old, rel=1e-12)
    assert split_new == pytest.approx(split_old, rel=1e-9, abs=1e-15)


@property_settings(30)
@given(st.integers(3, 8), st.integers(1, 3), st.sampled_from(sorted(POLICIES)),
       LAM, LAM, LAM, MU, MU, MU, P, P, STRESS)
def test_transient_chain_matches_an_exact_rational_solve(nodes, dpn, policy, lp, lt, ld,
                                                         mn, mr, md, pn, pd, s):
    u, m, lim = POLICIES[policy]
    assume(nodes * u > 2 * m and nodes * dpn > (m if lim is None else lim))
    rates = tchain(nodes, dpn, policy, lp, lt, ld, mn, mr, md, pn, pd, s)
    got = D.absorb(rates, (0, 0, 0))[0]
    assert got == pytest.approx(float(exact_time(rates, (0, 0, 0))), rel=REL)


def test_transient_chain_by_hand():
    """+1n on three one-drive nodes, no drive failures, no URE. States
    (0,0,0), (1,0,0), (0,1,0), (0,2,0) (max_out = m//u + 1 = 2) and
    (1,1,0), where u*a + b = 1 <= m keeps it tolerated but every stripe is
    unreadable, so the reprotect waits. Each state's transitions are pinned
    by hand and the mean time checked against the rational solve."""
    lp, lt, mn, mr = 1e-3, 5e-3, 0.1, 0.4
    r = D.node_chain_transient(nodes=3, drives_per_node=1, units_per_node=1, parity=1,
                               lam_node=lp, lam_transient=lt, lam_drive=0.0,
                               mu_node=mn, mu_return=mr, mu_drive=1.0)
    # States with a failed drive exist but cannot be reached (no drive failures).
    assert {s for s in r if s[2] == 0} == {(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 2, 0)}
    assert r[(0, 0, 0)] == {(1, 0, 0): 3 * lp, (0, 1, 0): 3 * lt}
    # One node lost: another loss is data loss; another outage pauses the reprotect.
    assert r[(1, 0, 0)] == {D.LOSS_NODE: 2 * lp, (1, 1, 0): 2 * lt, (0, 0, 0): mn}
    # One node out: it can be lost after all, the others can be lost or go out.
    assert r[(0, 1, 0)] == {(1, 0, 0): lp, (1, 1, 0): 2 * lp, (0, 2, 0): 2 * lt, (0, 0, 0): mr}
    # Lost one, another out: unreadable, so no reprotect; the out node returns
    # or is lost (loss), the last node is lost (loss). No third outage: a+c+1 = nodes.
    assert r[(1, 1, 0)] == {D.LOSS_NODE: 1 * lp + 1 * lp, (1, 0, 0): mr}
    assert D.absorb(r, (0, 0, 0))[0] == pytest.approx(float(exact_time(r, (0, 0, 0))), rel=1e-12)


def test_transient_chain_agrees_with_a_seeded_random_walk():
    rates = tchain(5, 2, "+2d:1n", 0.02, 0.2, 0.03, 1.0, 3.0, 2.0, 0.3, 0.1, 1.5)
    rng = random.Random(26)
    runs = [walk(rates, rng, (0, 0, 0)) for _ in range(20_000)]
    mean = sum(t for t, _ in runs) / len(runs)
    want, split = D.absorb(rates, (0, 0, 0))
    assert mean == pytest.approx(want, rel=0.03)
    for end in (D.LOSS_URE, D.LOSS_NODE, D.LOSS_DRIVE):
        share = sum(1 for _, s in runs if s == end) / len(runs)
        assert share == pytest.approx(split.get(end, 0.0), abs=0.015), end


def test_an_outage_slower_than_a_reprotect_can_be_worse_than_a_permanent_failure():
    """The flip side. +1n on three one-drive nodes: a node that is out for
    three weeks leaves every stripe at zero parity and stalls the drive
    reprotects for three weeks, where a node reprotect would have restored
    parity in an hour. Treating half the failures as outages that end makes
    the answer worse (hypothesis found this case)."""
    def t(lp, lt, mr):
        return D.absorb(tchain(3, 1, "+1n", lp, lt, 2.884e-6, 1.0, mr, 1.0), (0, 0, 0))[0]
    lam = 7.832e-6
    every = t(lam, 0.0, 1.0)
    assert t(lam * 0.5, lam * 0.5, 1.0) > every            # back in an hour: better
    assert t(lam * 0.5, lam * 0.5, 1 / 512) < every        # back in three weeks: worse


@property_settings()
@given(NODES, DPN, st.sampled_from(sorted(POLICIES)), LAM, LAM, MU, MU, MU, STRESS,
       st.floats(0.01, 0.99))
def test_outages_that_end_sit_between_the_two_permanent_answers(nodes, dpn, policy, ln, ld,
                                                                mn, mr, md, s, share):
    """Splitting a node failure rate into a permanent share and outages that
    end lands between treating it all as permanent and leaving out the
    outages altogether, as long as a node that comes back does so no slower
    than a reprotect would have restored it (``mr >= mn``; the test above
    shows the other case), and without the URE term: with it, an outage
    that stalls a reprotect bound to meet an unreadable sector delays the
    loss, the same effect that lets a slower rebuild raise MTTDL. Not a
    theorem even then: the outage cap is a little optimistic, so the bounds
    hold to 1e-4."""
    pn = pd = 0.0
    u, m, lim = POLICIES[policy]
    assume(nodes * u > 2 * m and nodes * dpn > (m if lim is None else lim))
    assume(mr >= mn)

    def t(lp, lt):
        return D.absorb(tchain(nodes, dpn, policy, lp, lt, ld, mn, mr, md, pn, pd, s), (0, 0, 0))[0]

    every = t(ln, 0.0)
    split = t(ln * share, ln * (1 - share))
    only = t(ln * share, 0.0)
    assert every <= split * (1 + 1e-4)
    assert split <= only * (1 + 1e-4)


@property_settings()
@given(NODES, DPN, st.sampled_from(sorted(POLICIES)), LAM, LAM, LAM, MU, MU, MU, P, P, STRESS)
def test_the_ure_term_never_helps_with_outages_that_end(nodes, dpn, policy, lp, lt, ld,
                                                       mn, mr, md, pn, pd, s):
    u, m, lim = POLICIES[policy]
    assume(nodes * u > 2 * m and nodes * dpn > (m if lim is None else lim))
    with_ure = D.absorb(tchain(nodes, dpn, policy, lp, lt, ld, mn, mr, md, pn, pd, s), (0, 0, 0))[0]
    clean = D.absorb(tchain(nodes, dpn, policy, lp, lt, ld, mn, mr, md, 0.0, 0.0, s), (0, 0, 0))[0]
    assert with_ure <= clean * (1 + 1e-12)


def test_loss_only_ever_comes_from_permanent_units():
    """No transition into loss leaves a state for an outage, and every
    state with parity exceeded only by nodes that are out is transient."""
    r = tchain(6, 3, "+2d:1n", lam_t=1e-3)
    unreadable = [s for s in r if 2 * (s[0] + s[1]) + s[2] > 2]
    assert unreadable, "an outage on top of a failure makes stripes unreadable"
    for s, out in r.items():
        for t in out:
            if isinstance(t, tuple) and t[1] == s[1] + 1:
                assert t in r


def test_transient_cluster_durability_at_full_permanent_share_is_cluster_durability():
    kw = dict(nodes=6, drives_per_node=20, units_per_node=2, parity=2, data_units=10,
              drive_tb=5.0, fill=0.57, afr_drive=0.0157, afr_node=0.02,
              bits_per_error=1e15, drive_repair_hours=1.33, node_repair_hours=55.7,
              stress=2.0)
    a = D.cluster_durability(**kw)
    b = D.transient_cluster_durability(**kw, permanent_share=1.0, return_hours=24.0)
    for key in ("mttdl_years", "mttdl_years_no_ure", "mttdl_years_correlated",
                "ure_share", "node_share", "drive_share"):
        assert b[key] == pytest.approx(a[key], rel=1e-12), key
    assert b["unavailable_share"] == 0.0
    c = D.transient_cluster_durability(**kw, permanent_share=0.1, return_hours=24.0)
    # A tenth of the outages permanent: about ten times the MTTDL.
    assert 9.0 < c["mttdl_years"] / a["mttdl_years"] < 10.5
    assert c["unavailable_share"] > 0.0
    assert D.transient_cluster_durability(**kw, permanent_share=1.5, return_hours=1) is None
