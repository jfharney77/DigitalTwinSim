"""DCI-048: hash collisions as balls in bins. The evaluator against the spec's
table, an independent dynamic programme, closed forms and seeded Monte Carlo
of the whole fabric (the randomness lives here, never in the engine)."""

from __future__ import annotations

import math
import random

import pytest

from app import ecmp
from app.engine import simulate
from app.models import FabricConfig, Scenario, Workload

# DCI-048 section 6: L = 4 leaves, so 2L = 8 groups.
TABLE = {
    2: {16: 0.439, 64: 0.222, 128: 0.157, 768: 0.064},
    4: {16: 0.957, 64: 0.468, 128: 0.328, 768: 0.132},
    8: {16: 1.787, 64: 0.844, 128: 0.585, 768: 0.231},
}
FLOWLET_BOUND = {2: 0.016, 4: 0.031, 8: 0.063}


def dp_p_max_le(flows: int, spines: int, k: int) -> float:
    """The spec's bin-by-bin binomial split, written independently of the
    module's roots-of-unity evaluator."""
    dp = {flows: 1.0}
    for b in range(spines, 0, -1):
        nxt: dict[int, float] = {}
        for r, w in dp.items():
            if b == 1:
                if r <= k:
                    nxt[0] = nxt.get(0, 0.0) + w
                continue
            q = 1.0 / b
            for j in range(0, min(k, r) + 1):
                p = math.comb(r, j) * q ** j * (1 - q) ** (r - j)
                nxt[r - j] = nxt.get(r - j, 0.0) + w * p
        dp = nxt
    return dp.get(0, 0.0)


@pytest.mark.parametrize("spines", sorted(TABLE))
def test_reproduces_the_spec_table_to_three_decimals(spines):
    for flows, want in TABLE[spines].items():
        assert round(ecmp.imbalance(flows, spines, 8), 3) == want
    assert ecmp.adaptive_imbalance(16, spines, 8) == pytest.approx(
        FLOWLET_BOUND[spines], abs=0.001)


@pytest.mark.parametrize("flows,spines", [(4, 4), (16, 4), (40, 8), (64, 2), (128, 4), (7, 3)])
def test_cdf_matches_an_independent_dynamic_programme(flows, spines):
    k0 = -(-flows // spines)
    for k in range(k0, min(flows, k0 + 12) + 1):
        assert ecmp.p_max_le(flows, spines, k) == pytest.approx(
            dp_p_max_le(flows, spines, k), abs=1e-10)


def test_no_collision_is_s_factorial_over_s_to_the_s():
    for s, want in ((2, 0.5), (4, 0.094), (8, 0.0024)):
        assert ecmp.p_no_collision(s, s, 1) == pytest.approx(math.factorial(s) / s ** s)
        assert round(ecmp.p_no_collision(s, s, 1), 4 if s == 8 else 3) == want


def test_monotone_in_flows_spines_and_groups():
    for s in (2, 3, 4, 6, 8):
        imb = [ecmp.imbalance(f, s, 8) for f in (8, 16, 32, 64, 128, 256, 512)]
        assert imb == sorted(imb, reverse=True), f"S={s}: not falling in F"
    for f in (16, 64, 256):
        imb = [ecmp.imbalance(f, s, 8) for s in (2, 3, 4, 5, 6, 7, 8)]
        assert imb == sorted(imb), f"F={f}: not rising in S"
        imb = [ecmp.imbalance(f, 4, g) for g in (2, 4, 8, 16, 32)]
        assert imb == sorted(imb), f"F={f}: not rising in groups"


def test_exact_and_normal_regimes_meet_at_the_switch_over():
    for s in (2, 4, 8):
        exact = ecmp.imbalance(ecmp.EXACT_MAX_FLOWS, s, 16)
        normal = ecmp.imbalance(ecmp.EXACT_MAX_FLOWS + 1, s, 16)
        assert normal <= exact
        assert normal == pytest.approx(exact, rel=0.03)


def test_degenerate_cases():
    assert ecmp.imbalance(0, 4, 8) == 0.0
    assert ecmp.imbalance(50, 1, 8) == 0.0
    assert ecmp.imbalance(1, 4, 1) == pytest.approx(3.0)   # one flow: max 1, fair 1/4
    assert ecmp.p_max_le(10, 3, 3) == 0.0                   # below ceil(F/S)


def _mc_group(flows: int, spines: int, groups: int, trials: int, rng: random.Random) -> float:
    total = 0
    for _ in range(trials):
        worst = 0
        for _g in range(groups):
            bins = [0] * spines
            for _f in range(flows):
                bins[rng.randrange(spines)] += 1
            worst = max(worst, max(bins))
        total += worst
    return total / trials


def test_monte_carlo_agrees_with_the_spec_examples():
    """The spec's own checks (seed 7, 20,000 trials there; fewer here)."""
    rng = random.Random(7)
    assert _mc_group(4, 4, 8, 4000, rng) == pytest.approx(ecmp.expected_fabric_max(4, 4, 8), rel=0.02)
    assert _mc_group(32, 8, 8, 2000, rng) == pytest.approx(ecmp.expected_fabric_max(32, 8, 8), rel=0.02)


def _derangement(n: int, rng: random.Random) -> list[int]:
    while True:
        p = list(range(n))
        rng.shuffle(p)
        if all(i != v for i, v in enumerate(p)):
            return p


def _mc_fabric(leaves: int, flows: int, spines: int, trials: int, rng: random.Random,
               balanced: bool = True) -> float:
    """The real fabric: every flow has a source leaf, a destination leaf and
    one hashed spine, and loads uplink (src, s) and downlink (s, dst), so
    downlink groups share flows with uplink groups. ``balanced``: every leaf
    receives exactly as many flows as it sends (F rounds of a random
    derangement, as in a collective or a permutation); otherwise each flow's
    destination is drawn uniformly from the other leaves."""
    total = 0
    for _ in range(trials):
        up = [[0] * spines for _ in range(leaves)]
        down = [[0] * spines for _ in range(leaves)]
        for _round in range(flows):
            perm = _derangement(leaves, rng) if balanced else None
            for src in range(leaves):
                if balanced:
                    dst = perm[src]
                else:
                    dst = rng.randrange(leaves - 1)
                    dst += dst >= src
                s = rng.randrange(spines)
                up[src][s] += 1
                down[dst][s] += 1
        total += max(max(max(r) for r in up), max(max(r) for r in down))
    return total / trials


CASES = [(4, 16, 4), (4, 64, 4), (8, 16, 4), (4, 4, 8), (4, 16, 8)]


@pytest.mark.parametrize("leaves,flows,spines", CASES)
def test_independence_is_within_two_percent_of_the_correlated_fabric(leaves, flows, spines):
    """With a balanced traffic matrix (the model's assumption: every leaf
    receives F flows) the only thing the formula ignores is that uplink and
    downlink groups share flows. Seeded Monte Carlo of the real fabric bounds
    that within 2%."""
    rng = random.Random(48)
    mc = _mc_fabric(leaves, flows, spines, 1500, rng)
    exact = ecmp.expected_fabric_max(flows, spines, 2 * leaves)
    assert mc == pytest.approx(exact, rel=0.02)


def test_unbalanced_destinations_collide_more_than_the_model_says():
    """Recorded limit (MODEL.md 3.6): when each flow's destination leaf is
    drawn at random, a leaf can receive more than F flows and the real worst
    link is 3 to 7% above the model's. The model is a lower bound there."""
    rng = random.Random(48)
    for leaves, flows, spines in ((4, 16, 4), (8, 16, 4)):
        mc = _mc_fabric(leaves, flows, spines, 1500, rng, balanced=False)
        exact = ecmp.expected_fabric_max(flows, spines, 2 * leaves)
        assert 1.0 < mc / exact < 1.10


def _worst(cfg: FabricConfig, wl: Workload) -> tuple[float, float]:
    s = simulate(Scenario(config=cfg, workload=wl, duration_s=10))[0][0]
    return s.worst_link_pct, s.ecmp.imbalance


DEFAULT = FabricConfig(product="sn6000", spines=4, leaves=4, endpoints_per_leaf=16,
                       downlink_gbps=400, uplink_gbps=800, lossless_roce=True)


def test_engine_reproduces_the_table_on_the_default_fabric():
    for spines in (2, 4, 8):
        cfg = DEFAULT.model_copy(update={"spines": spines})
        for pattern, fpe, flows in (("elephant", None, 16), ("uniform", 4, 64),
                                    ("uniform", None, 128), ("alltoall", None, 768)):
            wl = Workload(demand_gbps=1000, pattern=pattern, flows_per_endpoint=fpe)
            s = simulate(Scenario(config=cfg, workload=wl, duration_s=10))[0][0]
            assert s.ecmp.flows_per_group == flows and s.ecmp.groups == 8
            assert round(s.ecmp.imbalance_static, 3) == TABLE[spines][flows]


def test_more_spines_make_a_fixed_elephant_count_worse():
    wl = Workload(demand_gbps=4000, pattern="elephant")
    imb = [_worst(DEFAULT.model_copy(update={"spines": s}), wl)[1] for s in (2, 4, 8)]
    assert imb == sorted(imb) and imb[0] < imb[-1]


def test_many_small_flows_lower_the_worst_link():
    worst = [_worst(DEFAULT, Workload(demand_gbps=8000, pattern="uniform", flows_per_endpoint=f))[0]
             for f in (1, 4, 16, 64)]
    assert worst == sorted(worst, reverse=True) and worst[0] > worst[-1]


def test_adaptive_routing_pays_for_elephants_and_barely_for_mice():
    def gain(wl: Workload) -> float:
        static = _worst(DEFAULT, wl)[0]
        ar = _worst(DEFAULT.model_copy(update={"adaptive_routing": True}), wl)[0]
        return static / ar
    assert gain(Workload(demand_gbps=8000, pattern="elephant")) > 1.8
    assert gain(Workload(demand_gbps=8000, pattern="alltoall")) < 1.15


def test_campus_tree_has_no_ecmp_group():
    cfg = FabricConfig(product="e3200", spines=1, leaves=4, endpoints_per_leaf=48,
                       downlink_gbps=1, uplink_gbps=10)
    s = simulate(Scenario(config=cfg, workload=Workload(demand_gbps=24), duration_s=10))[0][0]
    assert s.ecmp is None
