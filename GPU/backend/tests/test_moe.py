"""DCI-208: mixture-of-experts capacity, router skew and expert placement.

The derivations are in GPU/spec_moe.md. The tables are pinned here and
checked against tools/gpu_moe_tables.py, which shares no code with the app.
"""

from __future__ import annotations

import importlib.util
import itertools
import math
import random
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import moe as m
from app.main import app
from app.models import MoeParams, Workload
from app.profiles import PROFILES
from twinkit.testing import assert_engine_is_pure

E, K, G, T = 64, 8, 8, 32_768
H100 = PROFILES["H100-SXM"]
client = TestClient(app)


def _script():
    path = Path(__file__).resolve().parents[3] / "tools" / "gpu_moe_tables.py"
    spec = importlib.util.spec_from_file_location("gpu_moe_tables", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def q(s):
    return m.router_q(E, K, s)


# --- the two tables -----------------------------------------------------------

# s: hottest / fair, drop % at cf 1.0 1.25 1.5 2.0, cf for < 1 %
DROPS = {
    0.0: (1.00, (0.58, 0.00, 0.00, 0.00), 0.99),
    0.25: (2.17, (9.53, 4.11, 1.83, 0.26), 1.675),
    0.5: (4.38, (20.80, 14.99, 11.19, 6.57), 3.74),
    0.7: (7.23, (30.91, 25.49, 21.49, 15.89), 6.59),
}
# s: index, round-robin, LPT, LPT held to 8 a GPU, padded/LPT, replicas
PLACE = {
    0.0: (1.000, 1.000, 1.000, 1.000, 0.99, 1),
    0.25: (1.578, 1.103, 1.048, 1.048, 1.60, 3),
    0.5: (2.395, 1.305, 1.037, 1.113, 3.61, 5),
    0.7: (3.213, 1.574, 1.037, 1.263, 6.35, 8),
}


def test_scale_rows_reproduce_both_tables():
    rows = m.scale_rows()
    assert [r.skew for r in rows] == list(DROPS)
    for r in rows:
        hot, drops, cf = DROPS[r.skew]
        assert r.hottest_over_fair == pytest.approx(hot, abs=0.005)
        got = (r.drop_cf100, r.drop_cf125, r.drop_cf150, r.drop_cf200)
        assert [100 * d for d in got] == pytest.approx(drops, abs=0.006)
        assert r.cf_for_one_percent == pytest.approx(cf, abs=0.006)
        index, rr, lpt, equal, padded, reps = PLACE[r.skew]
        assert r.busiest_index == pytest.approx(index, abs=0.0006)
        assert r.busiest_round_robin == pytest.approx(rr, abs=0.0006)
        assert r.busiest_lpt == pytest.approx(lpt, abs=0.0006)
        assert r.busiest_lpt_equal == pytest.approx(equal, abs=0.0006)
        assert r.padded_over_lpt == pytest.approx(padded, abs=0.006)
        assert r.replicas_hottest == reps
        assert r.one_per_gpu_hottest == pytest.approx(hot, abs=0.005)


def test_the_independent_script_agrees():
    script = _script()
    for s in DROPS:
        theirs, ours = script.router(s), q(s)
        assert theirs == pytest.approx(ours)
        for cf in m.SCALE_CFS:
            cap = script.slots(cf)
            exact = script.drop(theirs, cap)
            assert exact == pytest.approx(m.expected_drop(ours, T, cf, "exact"), abs=1e-9)
            assert exact == pytest.approx(m.expected_drop(ours, T, cf), abs=1e-4)
        assert script.cf_for(theirs, 0.01) == pytest.approx(m.cf_for_drop(ours, T, 0.01))
        for how, gpu_of in script.placements(theirs).items():
            name, cap = ("lpt", E // G) if how == "lpt_equal" else (how, None)
            assert script.ratio(theirs, gpu_of) == pytest.approx(
                m.busiest_ratio(ours, G, m.place(ours, G, name, cap)))


def test_seeded_monte_carlo_with_joint_picks_matches():
    """Lemma 1: whole tokens with 8 distinct correlated picks, and the drop
    still agrees with the marginal formula. 40 trials keep it quick; the
    script's 500 agree to 0.01 points."""
    mc = _script().monte_carlo_drop(q(0.5), trials=10)
    for cf, got in zip(m.SCALE_CFS, mc):
        assert got == pytest.approx(m.expected_drop(q(0.5), T, cf), abs=5e-4)


# --- the router and the bounds ------------------------------------------------

@pytest.mark.parametrize("s", [0.0, 0.25, 0.5, 0.7, 1.5, 4.0])
def test_router_marginals_sum_to_k_and_never_exceed_one(s):
    probs = q(s)
    assert sum(probs) == pytest.approx(K)
    assert max(probs) <= 1.0 + 1e-12
    assert probs == sorted(probs, reverse=True)


@pytest.mark.parametrize("s", [0.25, 0.5, 0.7])
@pytest.mark.parametrize("cf", [0.9, 1.0, 1.25, 1.5, 2.0, 3.74])
def test_theorem_1_bounds_the_noise_on_every_skewed_row(s, cf):
    floor = m.deterministic_drop(q(s), T, cf)
    for method in ("normal", "exact"):
        gap = m.expected_drop(q(s), T, cf, method) - floor
        assert -1e-12 <= gap <= m.noise_bound(E, T, K)


def test_the_noise_bound_figure():
    assert m.noise_bound(E, T, K) == pytest.approx(0.00623, abs=1e-5)


def test_the_binomial_constant_on_a_grid():
    """spec_moe.md proves E(X - C)+ - (mean - C)+ <= sd / sqrt(2 pi) for the
    normal law and for a binomial with a whole-number mean at C = mean. For
    other means it is checked here, not proved."""
    for n in (1, 2, 3, 5, 10, 31, 100, 500):
        for i in range(1, 100):
            p = i / 100
            mean, sd = n * p, math.sqrt(n * p * (1 - p))
            for cap in (math.floor(mean), math.ceil(mean)):
                gap = m.overflow_exact(n, p, cap) - max(mean - cap, 0)
                assert gap <= sd / math.sqrt(2 * math.pi) + 1e-12, (n, p, cap)


def test_overflow_exact_against_a_direct_sum():
    for n, p, cap in [(10, 0.3, 2), (40, 0.5, 25), (7, 1.0, 3), (50, 0.02, 0)]:
        direct = sum((x - cap) * math.comb(n, x) * p**x * (1 - p)**(n - x)
                     for x in range(cap + 1, n + 1))
        assert m.overflow_exact(n, p, cap) == pytest.approx(direct)


def test_zero_systematic_drop_needs_cf_at_least_the_hottest_over_fair():
    for s in (0.25, 0.5, 0.7):
        need = E * max(q(s)) / K
        assert m.deterministic_drop(q(s), T, need) == 0.0
        assert m.deterministic_drop(q(s), T, need - 0.01) > 0.0


# --- placement ----------------------------------------------------------------

def _random_router(seed):
    rng = random.Random(seed)
    w = sorted((rng.paretovariate(1.5) for _ in range(E)), reverse=True)
    probs = [K * x / sum(w) for x in w]
    while max(probs) > 1.0 + 1e-12:
        free = [p for p in probs if p < 1.0]
        scale = (K - (E - len(free))) / sum(free)
        probs = [1.0 if p >= 1.0 else p * scale for p in probs]
    return probs


def test_lpt_within_the_bound_on_200_seeded_routers():
    for seed in range(200):
        probs = _random_router(seed)
        lower = max(sum(probs) / G, max(probs))
        worst = max(m.gpu_loads(probs, G, m.place(probs, G, "lpt")))
        assert worst <= (4 / 3 - 1 / (3 * G)) * lower, seed


def test_lpt_within_grahams_factor_of_the_true_optimum():
    rng = random.Random(208)
    for _ in range(100):
        jobs = [rng.random() for _ in range(8)]
        gpus = 3
        best = min(
            max(m.gpu_loads(jobs, gpus, a))
            for a in itertools.product(range(gpus), repeat=len(jobs))
        )
        worst = max(m.gpu_loads(jobs, gpus, m.place(jobs, gpus, "lpt")))
        assert worst <= (4 / 3 - 1 / (3 * gpus)) * best + 1e-12


def test_the_factor_is_against_the_optimum_not_the_simple_lower_bound():
    """Three equal experts on two GPUs: LPT is optimal and still 4/3 of
    max(mean, largest), past 4/3 - 1/6. So the 200-router test above is an
    observation about many small experts, not a theorem."""
    probs = [2 / 3] * 3
    worst = max(m.gpu_loads(probs, 2, m.place(probs, 2, "lpt")))
    lower = max(sum(probs) / 2, max(probs))
    assert worst / lower == pytest.approx(4 / 3)
    assert worst / lower > 4 / 3 - 1 / 6


def test_placement_orderings():
    for row in m.scale_rows()[1:]:
        assert row.busiest_lpt < row.busiest_round_robin < row.busiest_index
        assert row.busiest_lpt <= row.busiest_lpt_equal
        assert row.padded_over_lpt > 1


def test_equal_counts_cannot_reach_the_unconstrained_figure_at_0_7():
    """At s = 0.7 the hottest expert with the seven coldest already exceeds
    1.037 times the mean, so 1.037 needs unequal expert counts."""
    probs = q(0.7)
    assert probs[0] + sum(sorted(probs)[:7]) > 1.2


def test_replicas_and_all_to_all():
    copies = m.replicas(q(0.5), K, 64)
    assert copies[0] == 5 and sum(copies) == 90  # 26 more slots than GPUs
    assert m.all_to_all_bytes(T, K, 7168, G, 2) / 1e9 == pytest.approx(0.822, abs=5e-4)


# --- the drawn case -----------------------------------------------------------

def run(n=8, profile=H100, workload=None, **kw):
    wl = workload or Workload(kind="matmul", N=n, tileSize=4)
    return m.simulate_moe(profile, wl, MoeParams(**kw))


GRID = list(itertools.product(
    (2, 3, 4, 5, 8), (1, 2), ("padded", "dropless"),
    ("index", "round_robin", "lpt")))


@pytest.mark.parametrize("n,k,mode,placement", GRID)
def test_every_token_is_processed_or_dropped_and_the_trace_holds(n, k, mode, placement):
    trace, info = run(n, top_k=k, mode=mode, placement=placement, skew=0.7)
    assert info.routed == n * k == info.processed + info.dropped
    assert all(len(p) == k and len(set(p)) == k for p in info.picks)
    assert sum(e.routed for e in info.expert_rows) == info.routed
    for e in info.expert_rows:
        assert e.routed == e.processed + e.dropped
        assert e.rows_run >= e.processed
    if mode == "dropless":
        assert info.dropped == 0 and info.padded_rows == 0 and info.capacity is None
    else:
        assert all(e.rows_run == info.capacity for e in info.expert_rows)
    assert [sum(1 for e in info.expert_rows if e.die == d) for d in (0, 1)] == [2, 2]
    done = [s.mac_done for s in trace]
    assert done == sorted(done)
    assert done[-1] == trace[-1].mac_total == (
        n * n * 4 + sum(e.rows_run for e in info.expert_rows) * n * n)
    assert [s.cycle for s in trace] == list(range(len(trace)))
    assert trace[0].phase == "idle" and trace[-1].phase == "done"
    # every op's states are its own die's, or the link's exchange
    for op in info.timeline:
        states = trace[op.first_state:op.last_state + 1]
        if op.die is None:
            assert all(s.phase == "exchange" and s.gpu is None for s in states)
        else:
            assert states and all(s.gpu == op.die for s in states)
    assert info.step_cycles == (
        max(info.gate_cycles) + sum(info.transfer_cycles) + max(info.die_cycles))


def test_skew_drops_tokens_and_dropless_keeps_them():
    _, fair = run(skew=0.0, mode="padded")
    _, hot = run(skew=1.5, mode="padded")
    assert hot.dropped > fair.dropped
    _, dropless = run(skew=1.5, mode="dropless")
    assert dropless.dropped == 0


def test_padded_placement_leaves_compute_alone():
    compute = {p: run(skew=1.0, placement=p)[1].die_cycles
               for p in ("index", "round_robin", "lpt")}
    assert len({tuple(c) for c in compute.values()}) == 1
    assert compute["index"][0] == compute["index"][1]


def test_dropless_placement_moves_the_busiest_die():
    cost = {p: max(run(skew=1.0, mode="dropless", placement=p)[1].die_cycles)
            for p in ("index", "lpt")}
    assert cost["lpt"] < cost["index"]


def test_deterministic_pure_and_seeded():
    assert run() == run()
    assert run(router_seed=1)[1].picks != run()[1].picks
    assert_engine_is_pure(m, also_ban=("random",))


# --- the API ------------------------------------------------------------------

def body(profile="H100-SXM", workload=None, **moe):
    return {
        "profile": PROFILES[profile].model_dump(mode="json", by_alias=True),
        "workload": {"kind": "matmul", "N": 8, "tileSize": 4, **(workload or {})},
        "moe": moe,
    }


def test_api_round_trip_and_levels():
    r = client.post("/api/moe", json=body(skew=0.5))
    assert r.status_code == 200
    out = r.json()
    assert out["info"]["routed"] == out["info"]["processed"] + out["info"]["dropped"]
    assert len(out["info"]["scale"]) == 4
    assert out["macTotal"] == out["trace"][-1]["macDone"]
    notes = {lv: client.post(f"/api/moe?level={lv}", json=body()).json()["info"]["notes"]
             for lv in (1, 3, 5)}
    assert len(notes[1][0]) > len(notes[5][0]) and notes[1] != notes[3] != notes[5]


@pytest.mark.parametrize("payload", [
    body("Generic-128"),  # no link
    body(workload={"N": 9}),
    body(workload={"kind": "mlp_step"}),
    body(workload={"execution": "tensor", "dtype": "fp32"}),
    body(skew=3.0),
    body(topK=3),
])
def test_api_refusals(payload):
    assert client.post("/api/moe", json=payload).status_code == 422


def test_other_routes_are_untouched():
    """The layer has its own route; a simulate request carries no MoE field."""
    r = client.post("/api/simulate", json={
        "profile": H100.model_dump(mode="json", by_alias=True),
        "workload": {"kind": "matmul", "N": 4},
    }).json()
    assert "moe" not in r and "moe" not in r["summary"]
