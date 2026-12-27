"""DCI-005: the tile / double-buffer / execution autotuner."""

from __future__ import annotations

import ast
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.engine import analyze, attach_energy, simulate
from app.main import app
from app.models import Workload
from app.profiles import GENERIC_128, H100_SXM, MI300X, PROFILES, RTX_4060_LAPTOP
from app.tune import autotune, ledger, pareto_front, tile_candidates

client = TestClient(app)


# --- the closed-form ledger is the trace's ledger ---------------------------

LEDGER_CASES = [
    (name, kw)
    for name in ("Generic-128", "RTX-4060-Laptop", "H100-SXM", "MI300X")
    for kw in (
        dict(N=4, tile_size=0),
        dict(N=6, tile_size=2),
        dict(N=7, tile_size=3),
        dict(N=9, tile_size=4),
        dict(N=8, tile_size=1),
        dict(N=5, M=7, K=3, tile_size=2),
        dict(N=12, tile_size=5, dtype="fp16", execution="tensor"),
        dict(N=10, tile_size=3, dtype="fp8", execution="tensor"),
        dict(N=16, tile_size=16),
    )
]


@pytest.mark.parametrize("double_buffer", [False, True])
@pytest.mark.parametrize("name,kw", LEDGER_CASES)
def test_ledger_equals_the_trace_ledger(name, kw, double_buffer):
    p = PROFILES[name]
    if kw.get("execution") == "tensor" and (
        p.tensor is None or kw["dtype"] not in p.tensor.multipliers
    ):
        pytest.skip("no tensor path for this dtype")
    w = Workload(**kw, double_buffer=double_buffer)
    trace = simulate(p, w)
    s = attach_energy(analyze(p, w), trace)
    energy, cycles = ledger(p, w)
    assert cycles == sum(x.cycle_cost for x in trace)
    assert energy == pytest.approx(s.energy_joules, rel=1e-12)


# --- the search -------------------------------------------------------------


def brute_force(profile, w, metric):
    """Every configuration the tuner claims to search, measured the slow way
    (full trace for energy, analyze() for cycles)."""
    vals = []
    exes = ["cuda"] + (
        ["tensor"] if profile.tensor and w.dtype in profile.tensor.multipliers else []
    )
    for ex in exes:
        for t in tile_candidates(w):
            for db in (False, True):
                wc = w.model_copy(update={"tile_size": t, "double_buffer": db, "execution": ex})
                s = analyze(profile, wc)
                if metric == "cycles":
                    vals.append(s.pipelined_cycles if db else s.serial_cycles)
                else:
                    e = attach_energy(s, simulate(profile, wc))
                    vals.append(getattr(e, metric))
    return vals


@pytest.mark.parametrize(
    "profile,kw",
    [
        (GENERIC_128, dict(N=8)),
        (RTX_4060_LAPTOP, dict(N=10, dtype="fp16")),
        (H100_SXM, dict(N=9, M=6, K=11, dtype="fp8")),
    ],
)
@pytest.mark.parametrize("metric", ["cycles", "energy_joules", "joules_per_mac"])
def test_winner_is_the_brute_force_minimum(profile, kw, metric):
    w = Workload(**kw)
    r = autotune(profile, w)
    field = {"cycles": "best_cycles", "energy_joules": "best_energy",
             "joules_per_mac": "best_joules_per_mac"}[metric]
    won = getattr(r.configs[getattr(r, field)], metric)
    brute = brute_force(profile, w, metric)
    assert len(brute) == len(r.configs)
    assert won == pytest.approx(min(brute), rel=1e-12)
    assert all(getattr(c, metric) >= won - 1e-9 for c in r.configs)


def test_search_space_and_skips():
    r = autotune(GENERIC_128, Workload(N=8))
    # Generic-128 has no tensor units: cuda only, 8 tile values x 2 schedules.
    assert len(r.configs) == 16
    assert [s.execution for s in r.skipped] == ["tensor"]
    assert "no tensor units" in r.skipped[0].reason
    h = autotune(H100_SXM, Workload(N=8, dtype="fp32"))
    assert "no tensor path for fp32" in h.skipped[0].reason
    h16 = autotune(H100_SXM, Workload(N=8, dtype="fp16"))
    assert len(h16.configs) == 32 and h16.skipped == []
    assert {c.execution for c in h16.configs} == {"cuda", "tensor"}


def test_the_best_tile_differs_between_profiles():
    # N = 64, fp32, cycles: the laptop part wants 16x16 tiles, H100 8x8 and
    # the 8-SM teaching die 4x4 (bandwidth vs compute rate sets how small a
    # tile can be before its loads stop hiding behind compute).
    tiles = {}
    for p in (GENERIC_128, RTX_4060_LAPTOP, H100_SXM):
        r = autotune(p, Workload(N=64))
        tiles[p.name] = r.configs[r.best_cycles].tile_size
    assert tiles == {"Generic-128": 4, "RTX-4060-Laptop": 16, "H100-SXM": 8}


@pytest.mark.parametrize("name", list(PROFILES))
def test_double_buffering_never_loses_on_the_same_tile(name):
    r = autotune(PROFILES[name], Workload(N=24, dtype="fp16"))
    by = {(c.tile_size, c.execution, c.double_buffer): c for c in r.configs}
    for (t, ex, db), c in by.items():
        if db:
            assert c.cycles <= by[(t, ex, False)].cycles
    win = r.configs[r.best_cycles]
    if win.double_buffer:
        serial_best = min(
            c.cycles for c in r.configs
            if not c.double_buffer and c.tile_size == win.tile_size
        )
        assert win.cycles <= serial_best


def test_pareto_front_is_exactly_the_undominated_set():
    r = autotune(RTX_4060_LAPTOP, Workload(N=16, dtype="fp16"))
    front = set(r.pareto)
    assert r.best_cycles in front or any(
        r.configs[i].cycles == r.configs[r.best_cycles].cycles for i in front
    )
    for i, a in enumerate(r.configs):
        dominated = any(
            b.cycles <= a.cycles and b.energy_joules <= a.energy_joules
            and (b.cycles < a.cycles or b.energy_joules < a.energy_joules)
            for b in r.configs
        )
        assert (i in front) == (not dominated)
    assert pareto_front(r.configs) == r.pareto


def test_deterministic_and_reasons_are_plain_numbers():
    a = autotune(H100_SXM, Workload(N=32, dtype="fp16"))
    b = autotune(H100_SXM, Workload(N=32, dtype="fp16"))
    assert a == b
    win = a.configs[a.best_cycles]
    assert str(win.bytes_moved) in a.reason_cycles
    if win.double_buffer:
        assert f"{round(100 * win.hidden_load_fraction)}%" in a.reason_cycles


def test_tune_module_is_pure():
    src = Path(__file__).resolve().parents[1] / "app" / "tune.py"
    tree = ast.parse(src.read_text())
    banned = {"fastapi", "time", "random", "os", "pathlib", "datetime", "io", "json"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert not {a.name.split(".")[0] for a in node.names} & banned
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            assert node.module.split(".")[0] not in banned
        elif isinstance(node, ast.Name):
            assert node.id not in ("open", "print")


def test_largest_profile_at_n64_answers_in_under_a_second():
    t0 = time.perf_counter()
    r = client.post(
        "/api/tune",
        json={"profile": MI300X.model_dump(by_alias=True),
              "workload": {"N": 64, "dtype": "fp16"}},
    )
    elapsed = time.perf_counter() - t0
    assert r.status_code == 200
    assert elapsed < 1.0, elapsed
    body = r.json()
    assert len(body["configs"]) == 256
    assert {"bestCycles", "bestEnergy", "bestJoulesPerMac", "pareto",
            "reasonCycles", "reasonEnergy", "skipped", "dtype"} <= set(body)
    assert {"tileSize", "effectiveTile", "doubleBuffer", "execution", "cycles",
            "energyJoules", "joulesPerMac", "ledgerCycles", "bytesMoved",
            "loadCycles", "computeCycles", "hiddenLoadFraction",
            "regime"} == set(body["configs"][0])


def test_endpoint_refuses_what_it_does_not_search():
    p = GENERIC_128.model_dump(by_alias=True)
    r = client.post("/api/tune", json={"profile": p, "workload": {"N": 4, "kind": "mlp_step"}})
    assert r.status_code == 422
    assert "matmul" in r.json()["detail"]


def test_a_winner_replays_to_the_same_numbers():
    # Loading the winner into the player must show what the tuner promised.
    r = autotune(H100_SXM, Workload(N=12, dtype="fp16"))
    for idx in (r.best_cycles, r.best_energy):
        c = r.configs[idx]
        res = client.post(
            "/api/simulate",
            json={"profile": H100_SXM.model_dump(by_alias=True),
                  "workload": {"N": 12, "dtype": "fp16", "tileSize": c.tile_size,
                               "doubleBuffer": c.double_buffer,
                               "execution": c.execution}},
        ).json()["summary"]
        shown = res["pipelinedCycles"] if c.double_buffer else res["serialCycles"]
        assert shown == c.cycles
        assert res["energyJoules"] == pytest.approx(c.energy_joules, rel=1e-12)


@pytest.mark.parametrize("dtype", ["fp32", "fp16", "fp4"])
@pytest.mark.parametrize("m,k,n", [(8, 8, 8), (7, 7, 7), (5, 9, 6), (13, 4, 11)])
def test_grouped_byte_sum_equals_the_tile_walk(m, k, n, dtype):
    # analyze() sums load bytes per tile shape (DCI-005); the walk over every
    # (row, col, k) tile pair is the definition it must equal exactly.
    from app.engine import _load_bytes, _ranges
    from app.models import DTYPE_BITS

    for t in range(1, max(m, k, n) + 1):
        w = Workload(N=n, M=m, K=k, tile_size=t, dtype=dtype)
        walk = [
            _load_bytes(r0, r1, c0, c1, k0, k1, DTYPE_BITS[dtype])
            for r0, r1 in _ranges(m, t)
            for c0, c1 in _ranges(n, t)
            for k0, k1 in _ranges(k, t)
        ]
        s = analyze(GENERIC_128, w)
        assert s.bytes_moved == sum(walk)
        assert s.pipelined_cycles - s.serial_cycles == (
            max(1, -(-walk[0] // GENERIC_128.bandwidth.bytes_per_cycle))
            + max(s.compute_cycles_total, s.load_cycles_total
                  - max(1, -(-walk[0] // GENERIC_128.bandwidth.bytes_per_cycle)))
            - s.load_cycles_total - s.compute_cycles_total
        )
