"""DCI-045: speculative decoding. The draft buys tokens with idle arithmetic,
and the acceptance rate sets the price."""

from __future__ import annotations

import ast
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.models import Workload
from app.profiles import DEFAULT_PROFILE, H100_SXM, PROFILES
from app.spec_decode import (
    DRAFT_COST,
    Lcg,
    ToyLm,
    accept_or_resample,
    best_k,
    expected_tokens,
    run_passes,
    sample,
    simulate_speculative,
    speculative_pass,
    speedup,
    verify_cost,
)

# chi-square critical values at p = 0.001
CHI2_999 = {3: 16.27, 7: 24.32}


def chi_square(counts: list[int], probs: list[float]) -> float:
    total = sum(counts)
    return sum((c - total * p) ** 2 / (total * p) for c, p in zip(counts, probs) if p > 0)


# --- the closed form ------------------------------------------------------------

SPEC_TABLE = {  # alpha -> speedups at k = 1, 2, 4, 8 (c = 0.05, eps = 0.02)
    0.6: (1.47, 1.69, 1.77, 1.57),
    0.8: (1.65, 2.10, 2.59, 2.74),
    0.9: (1.74, 2.34, 3.15, 3.88),
}


def spec_v(k: int) -> float:
    return 1 + (k + 1) * 0.02


@pytest.mark.parametrize("alpha", sorted(SPEC_TABLE))
def test_the_spec_table_is_reproduced(alpha):
    got = tuple(round(speedup(alpha, k, 0.05, spec_v(k)), 2) for k in (1, 2, 4, 8))
    assert got == SPEC_TABLE[alpha]


def test_the_best_k_column():
    assert best_k(0.6, 0.05, spec_v) in (3, 4)
    assert round(speedup(0.6, best_k(0.6, 0.05, spec_v), 0.05, spec_v(4)), 2) == 1.77
    assert best_k(0.8, 0.05, spec_v) == 7
    assert round(speedup(0.8, 7, 0.05, spec_v(7)), 2) == 2.76
    assert best_k(0.9, 0.05, spec_v) == 8
    assert round(expected_tokens(0.6, 4), 2) == 2.31
    assert round(expected_tokens(0.8, 7), 2) == 4.16
    assert round(expected_tokens(0.9, 8), 2) == 6.13


def test_limiting_cases():
    for k in range(1, 9):
        assert expected_tokens(0.0, k) == 1.0  # every draft rejected
        assert expected_tokens(1.0, k) == k + 1  # every draft accepted
        # alpha near 1 approaches the k + 1 limit continuously
        assert expected_tokens(1 - 1e-9, k) == pytest.approx(k + 1, rel=1e-6)
    # k = 0 is plain decode: one token per step
    assert expected_tokens(0.7, 0) == 1.0 and speedup(0.7, 0, 0.05, 1.0) == 1.0
    # a hopeless draft only costs time
    assert speedup(0.0, 4, 0.05, 1.1) < 1


def test_expected_tokens_is_the_series():
    for a in (0.3, 0.6, 0.95):
        for k in range(9):
            assert expected_tokens(a, k) == pytest.approx(sum(a**i for i in range(k + 1)))


# --- the rejection rule ---------------------------------------------------------

def test_the_rule_reproduces_the_target_distribution():
    p = [0.5, 0.2, 0.2, 0.1]
    q = [0.1, 0.5, 0.1, 0.3]
    rng = Lcg(42)
    counts = [0] * 4
    for _ in range(20000):
        x = sample(q, rng.uniform())
        _, tok, _ = accept_or_resample(p, q, x, rng.uniform(), rng.uniform())
        counts[tok] += 1
    assert chi_square(counts, p) < CHI2_999[3]


def test_an_identical_draft_is_always_accepted():
    p = [0.4, 0.3, 0.2, 0.1]
    rng = Lcg(3)
    for _ in range(500):
        ok, _, ratio = accept_or_resample(p, p, sample(p, rng.uniform()), rng.uniform(), rng.uniform())
        assert ok and ratio == 1.0


def test_the_whole_pass_emits_tokens_distributed_as_the_target():
    """2,000 seeded passes from one context: the first emitted token follows
    the target's own next-token distribution (the draft is visibly wrong)."""
    probe = ToyLm(4, 8, 0, 2.0)
    p1, _, _ = probe.dist(probe.target, probe.first_input, probe.t_cache)
    q1, _, _ = probe.dist(probe.draft, probe.first_input, probe.d_cache)
    assert sum(abs(a - b) for a, b in zip(p1, q1)) > 0.1
    counts = [0] * 4
    for trial in range(2000):
        lm = ToyLm(4, 8, 0, 2.0)
        emitted, *_ = speculative_pass(lm, lm.first_input, 2, Lcg(10_000 + trial))
        counts[emitted[0]] += 1
    assert chi_square(counts, p1) < CHI2_999[3]


# --- measured alpha -------------------------------------------------------------

def alpha_of(passes):
    return sum(p.accepted for p in passes) / sum(len(p.ratio) for p in passes)


def test_a_noiseless_draft_is_the_target():
    passes, _ = run_passes(4, 8, 0, 0.0, 4, 20)
    assert alpha_of(passes) == 1.0
    assert all(len(p.emitted) == 5 for p in passes)


def test_measured_alpha_falls_as_draft_noise_rises():
    for seed in (1, 2):
        alphas = [alpha_of(run_passes(4, 8, seed, s, 4, 150)[0]) for s in (0.25, 1.0, 2.0)]
        assert alphas[0] > alphas[1] > alphas[2]


def test_tokens_per_pass_matches_the_closed_form_at_the_measured_alpha():
    k, n_pass = 4, 200
    for seed, noise in ((1, 1.0), (2, 2.0)):
        passes, _ = run_passes(4, 8, seed, noise, k, n_pass)
        a = alpha_of(passes)
        mean = sum(len(p.emitted) for p in passes) / n_pass
        # T = 1 + (accepted prefix, capped at k): P(T >= i + 1) = a^i
        e = expected_tokens(a, k)
        e2 = sum((2 * i + 1) * a**i for i in range(k + 1))  # E[T^2] = sum (2t-1) P(T>=t)
        se = math.sqrt(max(e2 - e * e, 1e-12) / n_pass)
        assert abs(mean - e) <= 4 * se + 1e-9, (mean, e, se)


# --- the engine's verification cost --------------------------------------------

def test_verify_cost_is_one_at_k0_and_bends_up_past_the_ridge():
    w = Workload(kind="llm_decode", N=8, dtype="fp16", speculativeK=4)
    v = [verify_cost(H100_SXM, w, k, 9) for k in range(9)]
    assert v[0] == 1.0
    assert all(b > a for a, b in zip(v, v[1:]))
    slopes = [b - a for a, b in zip(v, v[1:])]
    # flat-ish while the read dominates, steeper once the arithmetic does
    assert max(slopes[:2]) < min(slopes[3:])


# --- the trace ------------------------------------------------------------------

CASES = [
    (DEFAULT_PROFILE, dict(N=4, speculativeK=1)),
    (DEFAULT_PROFILE, dict(N=4, speculativeK=4, steps=3, tileSize=2)),
    (H100_SXM, dict(N=8, speculativeK=8, steps=2, dtype="fp16", kvLen=16)),
    (PROFILES["RTX-4060-Laptop"], dict(N=6, speculativeK=3, steps=4, draftNoise=0.0)),
]


@pytest.mark.parametrize("profile,kw", CASES)
def test_speculative_trace_keeps_the_invariants(profile, kw):
    w = Workload(kind="llm_decode", **kw)
    trace, info, spec, fields = simulate_speculative(profile, w)
    total = profile.total_cores()
    assert trace[0].phase == "idle" and trace[-1].phase == "done"
    assert trace[-1].mac_done == trace[-1].mac_total
    prev = 0
    for s in trace:
        assert prev <= s.mac_done <= s.mac_total
        prev = s.mac_done
        assert s.active_cores <= total and s.utilization == s.active_cores / total
    k = w.speculative_k
    assert info.ops_per_token == [k + 2] * w.steps
    assert len(info.ops) == w.steps * (k + 2)
    assert sum(s.op_name is not None and s.op_name.startswith("draft") for s in trace) == k * w.steps
    assert spec.tokens == sum(len(p.emitted) for p in info.spec_passes)
    assert fields["pipelined_cycles"] == sum(s.cycle_cost for s in trace[1:-1])
    # each pass emits between 1 and k + 1 tokens, the accepted prefix + one
    for p in info.spec_passes:
        assert len(p.emitted) == p.accepted + 1 and 0 <= p.accepted <= k
        assert p.emitted[: p.accepted] == p.proposed[: p.accepted]


def test_the_trace_is_deterministic():
    w = Workload(kind="llm_decode", N=4, speculativeK=3, steps=4)
    a = simulate_speculative(DEFAULT_PROFILE, w)
    b = simulate_speculative(DEFAULT_PROFILE, w)
    assert a[0] == b[0] and a[1] == b[1] and a[2] == b[2]


def test_validator_keeps_speculation_on_the_decode_path():
    with pytest.raises(ValidationError):
        Workload(kind="llm_decode", N=4, speculativeK=2, prefill=True)
    with pytest.raises(ValidationError):
        Workload(kind="llm_decode", N=4, speculativeK=2, attention="fused")
    with pytest.raises(ValidationError):
        Workload(kind="llm_decode", N=4, speculativeK=9)
    Workload(kind="matmul", N=4, speculativeK=2)  # other kinds ignore it


def test_module_is_pure():
    tree = ast.parse((Path(__file__).parents[1] / "app" / "spec_decode.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name == "math" for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level > 0 or node.module == "__future__"


# --- API ------------------------------------------------------------------------

def post(workload: dict, profile=DEFAULT_PROFILE):
    return TestClient(app).post("/api/simulate", json={
        "profile": profile.model_dump(by_alias=True, mode="json"), "workload": workload,
    })


def test_api_speculative_run():
    res = post({"kind": "llm_decode", "N": 4, "speculativeK": 4, "steps": 5}, H100_SXM)
    assert res.status_code == 200
    body = res.json()
    sp = body["summary"]["speculative"]
    assert sp["k"] == 4 and sp["draftCost"] == DRAFT_COST
    assert len(sp["byK"]) == 8 and 1 <= sp["bestK"] <= 8
    assert sp["speedupVsPlainDecode"] == pytest.approx(
        sp["plainCyclesPerToken"] / sp["cyclesPerToken"])
    assert len(body["llm"]["specPasses"]) == 5
    assert body["macTotal"] == body["trace"][-1]["macDone"]


def test_api_plain_decode_has_no_speculative_keys():
    body = post({"kind": "llm_decode", "N": 4}).json()
    assert "speculative" not in body["summary"]
    assert "specPasses" not in body["llm"]
    assert post({"kind": "llm_decode", "N": 4, "speculativeK": 2, "prefill": True}).status_code == 422
