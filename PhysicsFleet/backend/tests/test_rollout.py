"""DCI-083: staged rollouts and their blast radius (app/rollout.py).

Both of the spec's tables reproduced to one decimal, the closed form
against quadrature, the large-fleet limit 4/(lam D), the discrete optimiser
never worse than its start, the Gamma prior tending to the known hazard,
the patch budget's floor, and the guided scenario's narration pinned to the
engine. The default policy leaves every trace unchanged (golden digests).
"""

from __future__ import annotations

import math

import pytest

from app import rollout as ro
from app.engine import simulate
from app.models import FleetConfig, RolloutPolicy, RolloutStage, Scenario, SimEvent
from app.presets import EDGE_500, GUIDED_SCENARIOS
from twinkit.testing import assert_engine_is_pure

N = 500
LAM = 0.05
KNOWN = ro.Risk(LAM)
G3 = ro.Risk(LAM, 3.0)
G1 = ro.Risk(LAM, 1.0)
GUIDED = {g.id: g for g in GUIDED_SCENARIOS}


def test_rollout_module_is_pure():
    assert_engine_is_pure(ro)


@pytest.mark.parametrize("plan,E_end,known,a3,a1", [
    ([(500, 0.0)], 0, 500.0, 500.0, 500.0),
    ([(10, 3.0)], 30, 119.3, 155.2, 206.0),
    ([(10, 3.0), (100, 3.0)], 330, 30.1, 38.1, 68.9),
    ([(2 ** i, 1.0) for i in range(9)], 511, 15.1, 22.2, 52.4),
])
def test_the_plans_table(plan, E_end, known, a3, a1):
    assert ro.plan_exposure(plan) == E_end
    assert round(ro.blast_radius(plan, KNOWN, N), 1) == known
    assert round(ro.blast_radius(plan, G3, N), 1) == a3
    assert round(ro.blast_radius(plan, G1, N), 1) == a1
    # The path evaluator agrees with the discrete formula.
    assert ro.blast_radius_path(ro.plan_path(plan, N), KNOWN, N) == pytest.approx(
        ro.blast_radius(plan, KNOWN, N), abs=1e-3)


@pytest.mark.parametrize("D,E_end,B", [(3, 146.0, 25.6), (9, 189.3, 8.8)])
def test_the_continuous_optimum_rows(D, E_end, B):
    opt = ro.optimal_continuous(N, D, KNOWN)
    assert round(opt["E_end"], 1) == E_end
    assert round(opt["B"], 1) == B


def test_closed_form_against_quadrature():
    opt = ro.optimal_continuous(N, 3.0, KNOWN)
    assert round(opt["B"], 3) == 25.637
    # Integrate n*(E) f(E) directly, and the duration back to D.
    c, E_D = opt["c"], opt["E_end"]
    steps = 20000
    h = E_D / steps
    B = D = 0.0
    for i in range(steps):
        E = (i + 0.5) * h
        n = c * math.exp(LAM * E / 2)
        B += n * ro.density(E, KNOWN) * h
        D += h / n
    B += N * ro.survival(E_D, KNOWN)
    assert B == pytest.approx(25.637, abs=5e-4)
    assert D == pytest.approx(3.0, abs=1e-3)
    # In time, n*(t) = c / (1 - c lam t / 2) reaches N exactly at D.
    assert ro.optimal_n_of_t(N, 3.0, KNOWN, 3.0) == pytest.approx(N, rel=1e-9)


def test_the_best_blast_radius_forgets_the_fleet_size():
    D = 3.0
    big = ro.optimal_continuous(100_000, D, KNOWN)["B"]
    assert abs(big - 4 / (LAM * D)) / (4 / (LAM * D)) < 0.01


@pytest.mark.parametrize("risk,D,n0,B,known_in_world", [
    (G3, 3, 16.4, 43.2, 45.3),
    (G3, 10, 5.4, 15.0, 19.8),
    (G1, 3, 21.1, 87.9, 97.1),
    (G1, 10, 8.2, 42.0, 65.6),
])
def test_the_prior_table(risk, D, n0, B, known_in_world):
    opt = ro.optimal_continuous(N, D, risk)
    assert round(opt["n0"], 1) == n0
    assert round(opt["B"], 1) == B
    assert round(ro.known_plan_in_world(N, D, LAM, risk), 1) == known_in_world


def test_gamma_optimum_tends_to_the_known_hazard():
    known = ro.optimal_continuous(N, 3.0, KNOWN)["B"]
    gaps = [abs(ro.optimal_continuous(N, 3.0, ro.Risk(LAM, a))["B"] - known) for a in (3, 30, 300, 1000)]
    assert gaps == sorted(gaps, reverse=True)
    assert gaps[-1] / known < 0.005


def test_posterior_falls_as_quiet_exposure_builds():
    xs = [ro.posterior_bad(E, KNOWN) for E in (0, 5, 10, 20, 50, 100)]
    assert xs[0] == pytest.approx(0.05)
    assert all(a > b for a, b in zip(xs, xs[1:]))


@pytest.mark.parametrize("D,K,rate", [(9.0, 5, None), (6.25, 5, None), (12.5, 5, 80.0), (20.0, 6, 80.0)])
def test_optimal_stages_never_worse_than_its_start(D, K, rate):
    out = ro.optimal_stages(N, D, K, KNOWN, rate)
    assert out["B"] <= out["B_start"] + 1e-12
    assert ro.path_duration(out["path"]) == pytest.approx(D, abs=1e-9)
    # ... and it is a real plan: increasing stage sizes inside the fleet.
    sizes = [n for n, _ in out["plan"]]
    assert sizes == sorted(set(sizes)) and sizes[-1] < N
    # More stages approach the continuous bound, which no plan beats.
    assert out["B"] >= ro.optimal_continuous(N, D, KNOWN)["B"] - 1e-9 if rate is None else True


def test_the_spec_five_stage_sample_and_its_improvement():
    """The spec's 5-stage plan sampled from the D = 9 optimum gives 12.1;
    the optimiser takes it to 9.1 (continuous bound 8.8)."""
    out = ro.optimal_stages(N, 9.0, 5, KNOWN)
    assert round(out["B_start"], 1) == 12.1
    assert round(out["B"], 1) == 9.1


def test_the_patch_budget_is_a_floor_on_time():
    """80 nodes/day: in the 6.25-day patch window the only plan that
    finishes is the constant rate, so the 'optimum' is 50.1, not 12.6."""
    window = N / 80.0
    assert window == 6.25
    const = ro.blast_radius_path(ro.constant_rate_path(N, window), KNOWN, N)
    assert round(const, 1) == 50.1
    out = ro.optimal_stages(N, window, 5, KNOWN, 80.0)
    assert out["budget_bound"] and out["B"] == pytest.approx(const)
    assert round(ro.optimal_continuous(N, window, KNOWN)["B"], 1) == 12.6
    # Every step of a budgeted plan is no faster than the budget.
    path = ro.optimal_stages(N, 12.5, 5, KNOWN, 80.0)["path"]
    for (t0, n0), (t1, n1) in zip(path, path[1:]):
        if n1 > n0:
            assert (n1 - n0) / (t1 - t0) <= 80.0 + 1e-6


def test_detection_delay_adds_nodes():
    path = ro.constant_rate_path(N, 6.25)
    assert ro.blast_radius_path(path, KNOWN, N, 1.0) > ro.blast_radius_path(path, KNOWN, N, 0.0) + 50


def _run(policy: RolloutPolicy, **risk):
    g = GUIDED["widen-on-evidence"].scenario
    sc = g.model_copy(update={"config": EDGE_500.model_copy(update={"rollout": policy})})
    if risk:
        sc = sc.model_copy(update={"release": sc.release.model_copy(update=risk)})
    return simulate(sc)


def test_widen_on_evidence_variants_are_the_narration():
    g = GUIDED["widen-on-evidence"]
    got = {}
    for v in g.variants:
        sm = simulate(g.scenario.model_copy(update={"config": v.config}))[2]
        got[v.label] = (sm.blast_radius_nodes, sm.blast_radius_expected)
    vals = list(got.values())
    assert vals == [(47.1, 50.1), (10.0, 19.0), (7.0, 10.2), (10.0, 12.9), (500.0, 500.0)]
    text = g.narration[0]
    for quote in ("50.1", "47.1", "19.0", "10.2", "12.6", "12.9", "13.9"):
        assert quote in text, quote
    assert round(math.log(2) / LAM, 1) == 13.9
    assert g.variants[0].config == g.scenario.config


def test_outage_scales_with_the_nodes_reached():
    tr_all, _, all_sm = simulate(GUIDED["widen-on-evidence"].scenario.model_copy(
        update={"config": EDGE_500}))
    _, _, staged = _run(RolloutPolicy(mode="constant-rate"))
    # Every other outage is the same in both runs; the bad change's 240
    # minutes are scaled by 47.1 / 500.
    assert all_sm.outage_minutes - staged.outage_minutes == pytest.approx(240 * (1 - 47.1 / 500), abs=0.2)
    assert all_sm.blast_radius_nodes is None


def test_the_trace_stops_at_the_median_exposure():
    tr, log, sm = _run(RolloutPolicy(mode="optimal", duration_d=12.5))
    on = [s.rollout_nodes_on_release for s in tr if s.rollout_nodes_on_release is not None]
    assert on == sorted(on) and on[-1] == sm.blast_radius_nodes
    post = [s.rollout_posterior_bad_pct for s in tr if s.rollout_posterior_bad_pct is not None]
    assert post == sorted(post, reverse=True)
    assert tr[-1].rollout_exposure_node_days == round(math.log(2) / LAM, 2)
    assert any("Rollout widened" in e.message for e in log)
    assert any("First symptom" in e.message for e in log)


def test_a_gamma_prior_moves_the_trace_symptom():
    _, _, known = _run(RolloutPolicy(mode="constant-rate"))
    _, _, heavy = _run(RolloutPolicy(mode="constant-rate"), hazard_shape=1.0)
    # Lomax median b (2^(1/a) - 1) = 20 node-days at a = 1, above ln 2 / lam.
    assert heavy.blast_radius_nodes > known.blast_radius_nodes
    assert heavy.blast_radius_expected > known.blast_radius_expected


def test_default_policy_is_todays_single_wave():
    cfg = FleetConfig()
    assert cfg.rollout == RolloutPolicy() and cfg.rollout.mode == "all-at-once"
    assert "rollout" not in cfg.model_dump(by_alias=True)
    assert "release" not in Scenario().model_dump(by_alias=True)
    staged = EDGE_500.model_copy(update={"rollout": RolloutPolicy(
        mode="stages", stages=[RolloutStage(nodes=10, soak_d=3.0)])})
    assert FleetConfig.model_validate(staged.model_dump(by_alias=True)) == staged
    sc = Scenario(config=EDGE_500, duration_d=20, events=[SimEvent(at_d=5, action="bad-change")])
    tr, _, sm = simulate(sc)
    assert sm.blast_radius_nodes is None and tr[-1].rollout_nodes_on_release is None
    assert "blastRadiusNodes" not in sm.model_dump(by_alias=True)
