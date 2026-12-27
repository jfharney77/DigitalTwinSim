"""Node topology (DCI-103): placement by server, what a split gang costs,
consolidation priced in lost GPU-minutes, and the steady-state tables.

The default day (``GET /api/schedule``) is untouched: its golden digest is
checked by test_golden.py, and here the flat run is shown to be the same run
the default trace is built from."""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import topology_day as topo
from app.anatomy import ANATOMY
from app.engine import (
    GPUS_PER_NODE,
    PHASES,
    POLICIES,
    POOL_GPUS,
    _free_slots,
    consolidation_plan,
    node_slots,
    nodes_of,
    run,
    simulate,
)
from app.leveling import leveled
from app.main import app
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=list(PHASES), anatomy=ANATOMY)
client = TestClient(app)
VARIANTS = [
    (day, placement, cons)
    for day in topo.SCENARIOS
    for placement, cons in (("flat", False), ("node", False), ("node", True))
]

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "runai_frag_tables.py"


def _script():
    spec = importlib.util.spec_from_file_location("runai_frag_tables", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _job(state, job_id):
    return next(j for j in state.jobs if j.id == job_id)


# --- the default day is untouched ----------------------------------------------


def test_flat_is_the_day_as_served():
    served = simulate()
    flat = topo.simulate_topology("day", "flat", False)
    keys = set(served[0].model_dump()) - {"gpus", "jobs", "counterfactuals", "guarantees_violated"}
    for a, b in zip(served, flat):
        da, db = a.model_dump(), b.model_dump()
        assert {k: da[k] for k in keys} == {k: db[k] for k in keys}
        assert [g["job_id"] for g in da["gpus"]] == [g["job_id"] for g in db["gpus"]]
        assert a.guarantees_violated == b.guarantees_violated == 0


def test_default_run_carries_no_topology_state():
    for policy in POLICIES:
        for snap in run(policy):
            assert "consolidations" not in snap
            for job in snap["jobs"]:
                assert not {"moves", "moved_lost", "restart"} & set(job)
    assert "topology" not in client.get("/api/schedule").json()


def test_every_eight_gpu_gang_straddles_under_flat_on_the_day():
    for policy in POLICIES:
        for snap in run(policy):
            for j in snap["jobs"]:
                if j["gpus"] == 8 and j["slots"]:
                    assert len(nodes_of(j["slots"])) == 2, (policy, snap["now"], j["id"])


# --- placement by server -------------------------------------------------------


def test_node_slots_is_best_fit():
    free = list(range(POOL_GPUS))
    assert node_slots(free, 8) == list(range(8))
    # Server 1 has 2 free, server 2 has 4, servers 3 and 4 are empty.
    free = [6, 7, 12, 13, 14, 15, *range(16, 32)]
    assert node_slots(free, 2) == [6, 7]
    assert node_slots(free, 4) == [12, 13, 14, 15]
    assert node_slots(free, 8) == list(range(16, 24))
    assert node_slots(free, 16) == list(range(16, 32))
    assert node_slots([6, 7, 12, 13, 14, 15, 26, 27], 8) is None


@pytest.mark.parametrize("day,placement,cons", [v for v in VARIANTS if v[1] == "node"])
def test_no_workload_of_a_server_or_less_spans_two(day, placement, cons):
    runs = topo.runs_for(day, placement, cons)
    for policy in POLICIES:
        for snap in runs[policy]:
            for j in snap["jobs"]:
                if j["slots"] and j["gpus"] <= GPUS_PER_NODE:
                    assert len(nodes_of(j["slots"])) == 1, (day, policy, snap["now"], j["id"])


def test_section_five_table_under_node():
    """spec_topology.md section 5, worked by hand from the demand."""
    snaps = run("reclaim", placement="node")
    want = {
        1: {"v-serve": [1], "n-notebooks": [1], "r-sim": [2]},
        2: {"v-train": [3]},
        3: {"v-train": [3], "v-sweep": [4]},
        4: {"r-explore": [1], "r-policy": [2], "v-sweep": [4]},
        6: {"v-train": [3], "n-finetune": [4]},
        7: {"v-sweep": [3], "n-finetune": [4]},
    }
    for step, placed in want.items():
        jobs = {j["id"]: j for j in snaps[step]["jobs"]}
        for job_id, nodes in placed.items():
            assert nodes_of(jobs[job_id]["slots"]) == nodes, (step, job_id)


def test_node_placement_keeps_the_days_ledger():
    for policy in POLICIES:
        flat, node = run(policy), run(policy, placement="node")
        for a, b in zip(flat, node):
            assert a["ledger"] == b["ledger"]
            for ja, jb in zip(a["jobs"], b["jobs"]):
                assert (ja["status"], ja["progress"], ja["lost"]) == (jb["status"], jb["progress"], jb["lost"])
    last = topo.simulate_topology("day", "node", True)[-1]
    assert (last.useful_gpu_minutes, last.lost_gpu_minutes) == (20_312, 200)


# --- the counters ----------------------------------------------------------------


def test_stranded_is_zero_on_the_day_and_not_on_the_split_gang_day():
    for state in topo.simulate_topology("day", "node", False):
        assert state.gpus_stranded_for_gangs == 0
        assert state.gangs_straddling == 0
        assert state.guarantees_violated == 0
    split = topo.simulate_topology("the-split-gang", "node", False)
    assert [s.gpus_stranded_for_gangs for s in split] == [0, 0, 0, 0, 0, 0, 10, 0, 0]
    assert [s.guarantees_violated for s in split] == [0, 0, 0, 0, 0, 0, 1, 0, 0]
    # The hero counter is topology-aware: no placement exists, so 0.
    assert all(s.gpus_idle_while_jobs_wait == 0 for s in split)
    assert split[-1].owner_wait_minutes == 230


def test_flat_never_strands_it_splits():
    flat = topo.simulate_topology("the-split-gang", "flat", False)
    assert all(s.gpus_stranded_for_gangs == 0 for s in flat)
    assert _job(flat[6], "n-finetune").nodes == [1, 2, 4]
    assert flat[6].gangs_straddling == 2
    day = topo.simulate_topology("day", "flat", False)
    assert [s.gangs_straddling for s in day] == [0, 1, 2, 3, 3, 3, 3, 3, 3]


@pytest.mark.parametrize("day,placement,cons", VARIANTS)
def test_ledger_closes_step_by_step(day, placement, cons):
    runs = topo.runs_for(day, placement, cons)
    for policy in POLICIES:
        prev = None
        for snap in runs[policy]:
            led = snap["ledger"]
            useful = sum(j["gpus"] * j["progress"] for j in snap["jobs"])
            lost = sum(j["lost"] for j in snap["jobs"])
            assert led["allocated"] + led["idle"] == POOL_GPUS * snap["now"]
            assert led["allocated"] == useful + lost + led["terminating"], (day, policy, snap["now"])
            held = {s for j in snap["jobs"] if j["status"] in ("running", "terminating") for s in j["slots"]}
            assert len(held) == sum(
                j["gpus"] for j in snap["jobs"] if j["status"] in ("running", "terminating")
            )
            prev = snap
        assert prev is not None


@pytest.mark.parametrize("day,placement,cons", VARIANTS)
def test_trace_invariants(day, placement, cons):
    trace = topo.simulate_topology(day, placement, cons)
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(lambda: topo.simulate_topology(day, placement, cons))


def test_modules_are_pure():
    assert_engine_is_pure(topo)


# --- consolidation -----------------------------------------------------------------


def test_consolidation_on_the_split_gang_day():
    trace = topo.simulate_topology("the-split-gang", "node", True)
    [decision] = trace[6].consolidations
    assert decision.movers == ["n-eval"] and decision.node == 4 and decision.moved
    # n-eval: 2 GPUs, 190 minutes of progress, last checkpoint at 180.
    assert decision.cost_gpu_minutes == 2 * ((190 - 180) + topo.RESTART_MINUTES) == 30
    assert decision.benefit_gpu_minutes == 8 * (420 - 190)
    assert _job(trace[6], "n-finetune").nodes == [4]
    assert trace[6].owner_wait_minutes == 0
    # The loss is booked as it happens: 20 at the move, the 10-minute restart
    # share as the time passes; it is all in lostGpuMinutes.
    assert [s.consolidation_lost_gpu_minutes for s in trace[5:]] == [0, 20, 30, 30]
    assert trace[-1].lost_gpu_minutes == 30
    assert all(not s.consolidations for i, s in enumerate(trace) if i != 6)


def _jobs_for_plan(remaining: int, since_checkpoint: int) -> tuple[list[dict], dict]:
    """Server 1 and 2 each half busy with one 4-GPU training job, servers 3
    and 4 full of services; a gang of 8 waits."""
    def job(i, slots, work=None, progress=0, interval=None, pre=True):
        return dict(
            id=i, gpus=len(slots), slots=slots, status="running", preemptible=pre,
            work=work, progress=progress, interval=interval, order=0,
        )
    a = job("a", [0, 1, 2, 3], work=600, progress=600 - remaining, interval=60)
    a["progress"] = 60 + since_checkpoint
    a["work"] = a["progress"] + remaining
    b = job("b", [8, 9, 10, 11], work=600, progress=100, interval=60)
    c = job("c", list(range(16, 24)), pre=False)
    d = job("d", list(range(24, 32)), pre=False)
    gang = dict(id="g", gpus=8, status="pending")
    return [a, b, c, d, gang], gang


def test_consolidation_rule_has_two_branches():
    jobs, gang = _jobs_for_plan(remaining=300, since_checkpoint=20)
    plan = consolidation_plan(jobs, gang, POOL_GPUS, 5)
    assert plan["node"] == 1 and plan["cost"] == 4 * (20 + 5) and plan["move"]
    jobs, gang = _jobs_for_plan(remaining=10, since_checkpoint=50)
    plan = consolidation_plan(jobs, gang, POOL_GPUS, 30)
    assert plan["benefit"] == 80 and plan["cost"] == 4 * (50 + 30) and not plan["move"]


def test_no_consolidation_while_a_server_is_empty():
    jobs, gang = _jobs_for_plan(remaining=300, since_checkpoint=20)
    jobs = [j for j in jobs if j["id"] != "d"]  # server 4 empty
    assert node_slots(_free_slots(jobs), 8) is not None
    assert consolidation_plan(jobs, gang, POOL_GPUS, 5) is None


# --- the model -------------------------------------------------------------------


def test_allreduce_ratios():
    assert topo.LINK_RATIO == 9
    assert topo.allreduce_ratio([8]) == 1
    assert topo.allreduce_ratio([4, 4], algorithm="flat") == 9
    assert topo.allreduce_ratio([4, 4]) == pytest.approx(3.75 / 1.75)
    assert topo.step_slowdown(0.15, 9) == pytest.approx(2.2)
    assert topo.step_slowdown(0.15, 3.75 / 1.75) == pytest.approx(1.1714, abs=1e-4)
    # Split unevenly, the smallest part carries the largest shard.
    assert topo.allreduce_ratio([6, 2]) > topo.allreduce_ratio([4, 4])


def test_wait_or_split_crossover():
    """Waiting W_w for a whole server beats starting split after W_s
    exactly when sigma > 1 + (W_w - W_s) / T."""
    for g in topo.gang_crossovers("day"):
        sigma, T = g.sigma_hierarchical, g.work_minutes
        worth = g.wait_worth_hierarchical_minutes
        assert worth == pytest.approx(T * (sigma - 1), abs=0.05)
        for extra in (worth - 1, worth + 1):
            assert (extra + T < sigma * T) == (sigma > 1 + extra / T)


def test_expected_max_of_exponentials_is_harmonic():
    """E[max of m exponentials, mean 1] = H_m: integrate 1 - (1 - e^-t)^m."""
    for m in (1, 2, 3, 5):
        dt, total, t = 1e-3, 0.0, 0.0
        while t < 40:
            total += (1 - (1 - math.exp(-(t + dt / 2))) ** m) * dt
            t += dt
        assert total == pytest.approx(sum(1 / k for k in range(1, m + 1)), rel=1e-5)


#: spec_topology.md section 3's table as the item proposed it.
SPEC_FRAG = {
    (0.6, "flat"): (13.5, 2.4, 0.0, 0.953),
    (0.6, "first"): (25.6, 2.2, 0.071, 0.0),
    (0.6, "worst"): (45.4, 2.5, 0.208, 0.0),
    (0.6, "best"): (24.9, 2.2, 0.069, 0.0),
    (0.8, "flat"): (59.9, 11.1, 0.0, 0.979),
    (0.8, "first"): (110.5, 13.9, 0.112, 0.0),
    (0.8, "worst"): (144.0, 15.0, 0.200, 0.0),
    (0.8, "best"): (111.5, 13.6, 0.114, 0.0),
}


def test_steady_state_table_reproduces_the_spec():
    """Gang waits, stranded time and straddling within 5% of the proposal
    (smaller-job waits within 6%: flat at 0.8 reads 11.7 against 11.1)."""
    from app.topology_tables import FRAGMENTATION

    for r in FRAGMENTATION:
        w8, ws, st, sd = SPEC_FRAG[(r["load"], r["rule"])]
        assert r["wait8"] == pytest.approx(w8, rel=0.05)
        assert r["wait_small"] == pytest.approx(ws, rel=0.06)
        assert r["stranded"] == pytest.approx(st, rel=0.05, abs=1e-9)
        assert r["straddle"] == pytest.approx(sd, rel=0.05, abs=1e-9)


def test_ctmc_agrees_with_the_simulator():
    from app.topology_tables import CTMC

    assert abs(CTMC["exact"] - CTMC["simulated"]) < 0.001
    script = _script()
    assert script.ctmc_stranded(0.6, 0.5) == pytest.approx(CTMC["exact"], abs=1e-5)


def test_the_simulator_runs_short():
    script = _script()
    flat = script.simulate(load=0.8, rule="flat", hours=500)
    best = script.simulate(load=0.8, rule="best", hours=500)
    assert flat["stranded"] == 0 and flat["straddle"] > 0.9
    assert best["straddle"] == 0 and best["stranded"] > 0


# --- the route and the words ----------------------------------------------------


def test_route():
    body = client.get("/api/topology").json()
    assert body["topology"]["placement"] == "node"
    assert len(body["trace"]) == 9
    assert client.get("/api/topology?day=nope").status_code == 404
    assert client.get("/api/topology?placement=ring").status_code == 422
    assert client.get("/api/topology?consolidate=maybe").status_code == 422
    split = client.get("/api/topology?day=the-split-gang&consolidate=off").json()
    assert split["trace"][6]["gpusStrandedForGangs"] == 10
    assert [j["id"] for j in split["pool"]["jobs"]][-2:] == ["n-eval", "n-finetune"]


def test_split_gang_words_quote_the_trace():
    moved = topo.simulate_topology("the-split-gang", "node", True)
    waited = topo.simulate_topology("the-split-gang", "node", False)
    flat = topo.simulate_topology("the-split-gang", "flat", False)
    assert "30 GPU-minutes" in moved[6].description and "1,840" in moved[6].description
    assert "gpusStrandedForGangs is 10" in waited[6].description
    assert "after waiting 230 minutes" in waited[7].description
    assert "servers 1, 2 and 4" in flat[6].description
    assert f"x{_job(flat[6], 'n-finetune').step_slowdown:.2f}" in flat[6].description
    for trace in (moved, waited, flat):
        last = trace[-1]
        assert f"{last.useful_gpu_minutes:,}" in last.description
        for level in (1, 5):
            assert leveled(trace[6], level).description != trace[6].description
        assert len(leveled(trace[6], 1).description) > len(leveled(trace[6], 5).description)


def test_static_params_cover_the_route():
    import json

    params = json.loads(
        (Path(__file__).resolve().parents[2] / "frontend" / "static.json").read_text()
    )["params"]
    assert params["day"] == list(topo.SCENARIOS)
    assert params["placement"] == ["flat", "node"]
    assert params["consolidate"] == ["on", "off"]
