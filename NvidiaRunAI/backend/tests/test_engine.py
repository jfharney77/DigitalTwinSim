"""Full-trace invariants for the NVIDIA Run:ai scheduling engine.

House style: assert over the whole ``simulate()`` trace, no HTTP layer. Every
counter is recomputed here from the per-GPU, per-workload and per-project
tables the trace carries, so a counter typed in by hand would fail. The two
hero counters are tested in both halves: 0 under Run:ai's policy and above 0
in a counterfactual run of the same demand."""

from __future__ import annotations

from typing import get_args

import pytest
from pydantic import ValidationError

from app.anatomy import ANATOMY
from app.engine import (
    CATEGORY_PRIORITY,
    GPUS_PER_NODE,
    LOST_GPU_MINUTES_PER_TICK,
    NON_PREEMPTIBLE_FROM,
    PHASES,
    POLICIES,
    POOL_GPUS,
    POOL_INFO,
    QUOTAS,
    TICKS,
    checkpointed,
    cycle_cost_for,
    idle_while_jobs_wait,
    run,
    simulate,
)
from app.models import SchedulePhase, ScheduleState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = list(PHASES)
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
TRACE = simulate()


def _one(phase: str) -> ScheduleState:
    found = [s for s in TRACE if s.phase == phase]
    assert len(found) == 1, phase
    return found[0]


def _job(state: ScheduleState, job_id: str):
    return next(j for j in state.jobs if j.id == job_id)


def _cf(state: ScheduleState, policy: str):
    return next(c for c in state.counterfactuals if c.policy == policy)


def _pending(state: ScheduleState):
    return [j for j in state.jobs if j.status == "pending"]


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_phases_match_the_model():
    # The model's phases are the happy path's, in order, followed by the
    # ones only the failure scenario uses (tests/test_scenarios.py).
    declared = list(get_args(SchedulePhase))
    assert declared[: len(PHASE_ORDER)] == PHASE_ORDER
    assert declared[len(PHASE_ORDER):] == ["waits", "unhurt", "admitted"]
    assert list(dict.fromkeys(s.phase for s in TRACE)) == PHASE_ORDER
    assert len(TRACE) == len(TICKS) == 9
    assert [s.elapsed_minutes for s in TRACE] == list(TICKS)
    assert [s.clock for s in TRACE] == [
        "07:00", "08:00", "09:00", "10:00", "11:00", "14:10", "14:11", "18:00", "20:00",
    ]


def test_the_setup_is_what_the_copy_says():
    assert QUOTAS == {"vision": 12, "nlp": 12, "robotics": 8}
    assert sum(QUOTAS.values()) == POOL_GPUS == 32
    assert POOL_INFO.nodes * POOL_INFO.gpus_per_node == POOL_GPUS
    assert CATEGORY_PRIORITY == {"train": 40, "build": 125, "deploy": 150}
    for j in POOL_INFO.jobs:
        assert j.preemptible == (j.priority < NON_PREEMPTIBLE_FROM), j.id
        assert j.gpus <= QUOTAS[j.project], j.id


# --- the ledgers, recomputed from the tables ---------------------------------


def test_allocated_plus_idle_is_the_pool_on_every_step():
    for s in TRACE:
        assert len(s.gpus) == POOL_GPUS == s.pool_gpus
        busy = sum(g.status != "idle" for g in s.gpus)
        assert s.gpus_allocated == busy, s.step
        assert s.gpus_idle == sum(g.status == "idle" for g in s.gpus), s.step
        assert s.gpus_allocated + s.gpus_idle == POOL_GPUS, s.step


def test_the_gpu_table_and_the_job_table_agree():
    """Every held GPU belongs to exactly one workload that is running or
    terminating, and every such workload holds exactly its gang."""
    for s in TRACE:
        held: dict[str, int] = {}
        for g in s.gpus:
            assert g.node_region == f"node-{g.index // GPUS_PER_NODE + 1}"
            assert KIND[g.node_region] == "node"
            if g.status == "idle":
                assert g.job_id is None and g.project is None and not g.over_quota
            else:
                job = _job(s, g.job_id)
                assert job.status == g.status and job.project == g.project
                held[g.job_id] = held.get(g.job_id, 0) + 1
        holding = {j.id: j.gpus for j in s.jobs if j.status in ("running", "terminating")}
        assert held == holding, s.step


def test_each_projects_allocation_is_within_quota_plus_over_quota():
    for s in TRACE:
        for p in s.projects:
            mine = [g for g in s.gpus if g.project == p.id]
            assert p.allocated == len(mine), (s.step, p.id)
            assert p.over_quota == sum(g.over_quota for g in mine), (s.step, p.id)
            assert p.within_quota == sum(not g.over_quota for g in mine), (s.step, p.id)
            assert p.allocated == p.within_quota + p.over_quota
            assert p.within_quota <= p.quota == QUOTAS[p.id]
            assert p.over_quota == max(0, p.allocated - p.quota)
            assert p.unused_quota == p.quota - p.within_quota
            assert p.pending_jobs == sum(j.project == p.id for j in _pending(s))
        assert s.gpus_borrowed == sum(p.over_quota for p in s.projects), s.step
        assert s.gpus_borrowed == sum(g.over_quota for g in s.gpus), s.step


def test_borrowed_plus_idle_is_the_unused_quota():
    """Because the quotas add up to the pool, every borrowed GPU is somebody's
    unused quota, exactly."""
    for s in TRACE:
        unused = sum(p.unused_quota for p in s.projects)
        assert s.gpus_borrowed + s.gpus_idle == unused, s.step


def test_the_gpu_minute_ledger_closes_exactly():
    for s in TRACE:
        assert s.allocated_gpu_minutes + s.idle_gpu_minutes == POOL_GPUS * s.elapsed_minutes
        assert s.useful_gpu_minutes == sum(j.gpus * j.progress_minutes for j in s.jobs)
        assert s.lost_gpu_minutes == sum(j.lost_gpu_minutes for j in s.jobs)
        assert s.allocated_gpu_minutes == (
            s.useful_gpu_minutes + s.lost_gpu_minutes + s.terminating_gpu_minutes
        ), s.step
    for a, b in zip(TRACE, TRACE[1:]):
        dt = b.elapsed_minutes - a.elapsed_minutes
        assert b.allocated_gpu_minutes - a.allocated_gpu_minutes == a.gpus_allocated * dt
        assert b.idle_gpu_minutes - a.idle_gpu_minutes == a.gpus_idle * dt
        assert b.terminating_gpu_minutes - a.terminating_gpu_minutes == a.gpus_terminating * dt


def test_the_other_counters_are_recomputed_too():
    for s in TRACE:
        assert s.jobs_pending == len(_pending(s))
        assert s.gpus_terminating == sum(g.status == "terminating" for g in s.gpus)
        assert s.evictions == sum(j.evictions for j in s.jobs)
        for j in s.jobs:
            assert j.checkpointed_minutes == checkpointed(
                j.progress_minutes, j.checkpoint_interval_minutes
            )
            assert j.checkpointed_minutes <= j.progress_minutes


# --- the two hero counters, both halves --------------------------------------


def test_no_gpu_is_idle_while_a_job_that_fits_waits():
    """Recomputed from the tables with the engine's own definition, and with
    a blunter one: whenever anything is pending, nothing is idle."""
    for s in TRACE:
        waiting = sorted(_pending(s), key=lambda j: -j.priority)
        assert s.gpus_idle_while_jobs_wait == idle_while_jobs_wait(
            s.gpus_idle, [j.gpus for j in waiting]
        ) == 0, s.step
        if waiting:
            assert s.gpus_idle == 0, s.step


def test_something_did_wait_so_the_zero_means_something():
    assert any(_pending(s) for s in TRACE)
    assert max(s.gpus_borrowed for s in TRACE) == 10


def test_the_fence_leaves_gpus_idle_while_jobs_wait():
    """The other half: the same demand under a static partition."""
    static = [_cf(s, "static") for s in TRACE]
    assert [c.gpus_idle_while_jobs_wait for c in static] == [0, 0, 0, 8, 10, 2, 2, 2, 2]
    assert [c.gpus_idle for c in static] == [32, 22, 14, 14, 10, 2, 2, 2, 2]
    assert all(c.guarantees_violated == 0 and c.evictions == 0 for c in static)
    # Identical to Run:ai's run until the first over-quota request.
    for s, c in zip(TRACE[:3], static[:3]):
        assert (c.gpus_allocated, c.gpus_idle, c.jobs_pending) == (
            s.gpus_allocated, s.gpus_idle, s.jobs_pending
        )


def test_no_guarantee_is_violated():
    """A project waiting inside its own quota always has the GPUs it is owed
    already idle or already being freed."""
    for s in TRACE:
        assert s.guarantees_violated == 0, s.step
        incoming = s.gpus_idle + s.gpus_terminating
        for j in _pending(s):
            project = next(p for p in s.projects if p.id == j.project)
            entitled = project.allocated + j.gpus <= project.quota
            assert j.entitled == entitled, (s.step, j.id)
            if entitled:
                assert j.gpus <= incoming, (s.step, j.id)


def test_the_guarantee_was_actually_tested():
    """NLP asked for GPUs inside its quota at a moment when none were idle."""
    s = _one("return")
    job = _job(s, "n-finetune")
    assert job.status == "pending" and job.entitled
    assert s.gpus_idle == 0 and s.gpus_terminating == job.gpus == 8


def test_without_reclaim_the_guarantee_is_broken():
    """The other half: borrowing with nothing taken back."""
    free = [_cf(s, "noreclaim") for s in TRACE]
    assert [c.guarantees_violated for c in free] == [0, 0, 0, 0, 0, 1, 1, 0, 0]
    assert all(c.gpus_idle_while_jobs_wait == 0 for c in free)
    assert free[-1].owner_wait_minutes == 230
    assert free[-1].lost_gpu_minutes == 0 and free[-1].evictions == 0
    assert TRACE[-1].owner_wait_minutes == 1


def test_the_model_refuses_a_nonzero_hero_counter():
    """The claim is in the type, not only in the data."""
    for field in ("gpus_idle_while_jobs_wait", "guarantees_violated"):
        with pytest.raises(ValidationError):
            ScheduleState(**{**TRACE[0].model_dump(), field: 1})


def test_the_counterfactuals_are_runs_of_the_same_engine_and_demand():
    assert [c.policy for c in TRACE[0].counterfactuals] == ["static", "noreclaim"]
    assert set(POLICIES) == {"reclaim", "static", "noreclaim"} == {p.id for p in POOL_INFO.policies}
    demand = lambda snaps: [(j["id"], j["gpus"], j["submit"], j["work"]) for j in snaps[0]["jobs"]]
    runs = {p: run(p) for p in POLICIES}
    assert demand(runs["reclaim"]) == demand(runs["static"]) == demand(runs["noreclaim"])
    for i, s in enumerate(TRACE):
        for policy in ("static", "noreclaim"):
            c, jobs = _cf(s, policy), runs[policy][i]["jobs"]
            held = sum(j["gpus"] for j in jobs if j["status"] in ("running", "terminating"))
            assert c.gpus_allocated == held and c.gpus_idle == POOL_GPUS - held
            assert c.jobs_pending == sum(j["status"] == "pending" for j in jobs)
            assert c.useful_gpu_minutes == sum(j["gpus"] * j["progress"] for j in jobs)
            # Each policy's own GPU-minute ledger closes too.
            assert c.useful_gpu_minutes + c.lost_gpu_minutes + c.idle_gpu_minutes <= (
                POOL_GPUS * s.elapsed_minutes
            )
    for policy in ("static", "noreclaim"):
        last = _cf(TRACE[-1], policy)
        assert last.useful_gpu_minutes + last.idle_gpu_minutes == POOL_GPUS * TICKS[-1]


# --- the rules ---------------------------------------------------------------


def test_only_preemptible_workloads_ever_run_over_quota():
    for s in TRACE:
        for g in s.gpus:
            if g.over_quota:
                assert _job(s, g.job_id).preemptible, (s.step, g.job_id)


def test_a_non_preemptible_workload_is_never_evicted():
    for s in TRACE:
        for j in s.jobs:
            if not j.preemptible:
                assert j.evictions == 0 and j.status != "terminating"
                if j.status == "running":
                    assert j.waited_minutes == 0


def test_in_quota_comes_before_over_quota():
    """Nothing runs over quota at a step where an in-quota request is
    pending with idle GPUs it could use, and on the step where Robotics
    submits both kinds the pool fills with its in-quota job placed."""
    s = TRACE[4]
    assert _job(s, "r-policy").status == _job(s, "r-explore").status == "running"
    robotics = next(p for p in s.projects if p.id == "robotics")
    assert (robotics.within_quota, robotics.over_quota) == (8, 2)
    over = {g.job_id for g in s.gpus if g.over_quota and g.project == "robotics"}
    assert over == {"r-explore"}


def test_a_gang_is_bound_whole_or_not_at_all():
    for s in TRACE:
        for j in s.jobs:
            held = sum(g.job_id == j.id for g in s.gpus)
            assert held in (0, j.gpus), (s.step, j.id)
            assert (held == j.gpus) == (j.status in ("running", "terminating"))


def test_borrowing_starts_at_the_borrow_phase():
    for s in TRACE:
        if PHASE_ORDER.index(s.phase) < PHASE_ORDER.index("borrow"):
            assert s.gpus_borrowed == 0, s.step
    assert [s.gpus_borrowed for s in TRACE] == [0, 0, 0, 8, 10, 10, 2, 2, 0]


def test_the_reclaim_takes_only_over_quota_gpus_and_only_what_is_needed():
    before, signal, after = TRACE[4], _one("return"), _one("reclaim")
    victims = [j for j in signal.jobs if j.status == "terminating"]
    assert [j.id for j in victims] == ["v-sweep"]
    # Every GPU the victim held was over quota.
    assert all(g.over_quota for g in before.gpus if g.job_id == "v-sweep")
    need = _job(signal, "n-finetune").gpus
    assert sum(j.gpus for j in victims) == need
    # Robotics' borrowed GPUs were not needed and were not touched.
    assert _job(after, "r-explore").status == "running"
    assert _job(after, "r-explore").evictions == 0
    assert after.gpus_borrowed == 2
    # The freed GPUs went to the owner.
    freed = {g.index for g in signal.gpus if g.job_id == "v-sweep"}
    assert {g.index for g in after.gpus if g.job_id == "n-finetune"} == freed
    nlp = next(p for p in after.projects if p.id == "nlp")
    assert (nlp.allocated, nlp.over_quota) == (10, 0)


def test_reclaim_is_not_preemption_by_priority():
    signal = _one("return")
    assert _job(signal, "v-sweep").priority == _job(signal, "n-finetune").priority == 40
    assert _job(signal, "v-sweep").project != _job(signal, "n-finetune").project


def test_there_is_exactly_one_eviction_and_it_is_the_reclaim():
    assert [s.evictions for s in TRACE] == [0, 0, 0, 0, 0, 0, 1, 1, 1]
    assert TRACE[-1].owner_wait_minutes == TICKS[6] - TICKS[5] == 1


# --- the honest cost ---------------------------------------------------------


def test_the_lost_work_is_the_time_since_the_last_checkpoint():
    signal, after = _one("return"), _one("reclaim")
    sweep = _job(signal, "v-sweep")
    assert (sweep.progress_minutes, sweep.checkpointed_minutes) == (250, 225)
    assert sweep.checkpoint_interval_minutes == 45
    unsaved = sweep.progress_minutes - sweep.checkpointed_minutes
    evicted = _job(after, "v-sweep")
    assert evicted.status == "pending" and evicted.evictions == 1
    assert evicted.progress_minutes == sweep.checkpointed_minutes
    assert evicted.lost_gpu_minutes == unsaved * sweep.gpus == 200
    assert after.lost_gpu_minutes == 200 and signal.lost_gpu_minutes == 0
    assert [s.lost_gpu_minutes for s in TRACE] == [0, 0, 0, 0, 0, 0, 200, 200, 200]


def test_the_eviction_is_the_longest_stage_and_its_cost_is_the_lost_work():
    costs = [s.cycle_cost for s in TRACE]
    longest = max(range(len(TRACE)), key=lambda i: costs[i])
    assert TRACE[longest].phase == "reclaim"
    assert costs.count(max(costs)) == 1
    assert costs[longest] == cycle_cost_for(200) == 200 // LOST_GPU_MINUTES_PER_TICK == 8
    for i, s in enumerate(TRACE):
        lost_here = s.lost_gpu_minutes - (TRACE[i - 1].lost_gpu_minutes if i else 0)
        assert s.cycle_cost == cycle_cost_for(lost_here), s.step


def test_the_evicted_workload_resumes_from_its_checkpoint_inside_quota():
    after, resumed = _one("reclaim"), _one("resume")
    sweep = _job(resumed, "v-sweep")
    assert sweep.status == "running" and sweep.progress_minutes == 225
    assert sweep.waited_minutes == TICKS[7] - TICKS[6] == 229
    assert not any(g.over_quota for g in resumed.gpus if g.job_id == "v-sweep")
    assert _job(resumed, "v-train").status == "done"
    assert _job(after, "v-train").status == "running"
    assert "checkpoint-store" in resumed.active_regions
    final = _job(TRACE[-1], "v-sweep")
    assert final.progress_minutes == 225 + (TICKS[8] - TICKS[7])


def test_the_days_totals_are_what_the_copy_quotes():
    last = TRACE[-1]
    static, free = _cf(last, "static"), _cf(last, "noreclaim")
    assert (last.gpus_allocated, last.gpus_idle, last.jobs_pending) == (30, 2, 0)
    assert last.allocated_gpu_minutes == 20_520 and last.idle_gpu_minutes == 4_440
    assert last.useful_gpu_minutes == 20_312 and last.terminating_gpu_minutes == 8
    assert static.useful_gpu_minutes == 17_440 and static.idle_gpu_minutes == 7_520
    assert free.useful_gpu_minutes == 20_520
    assert last.useful_gpu_minutes - static.useful_gpu_minutes == 2_872
    assert free.useful_gpu_minutes - last.useful_gpu_minutes == 208
    # Under the fence one workload never ran, and the sweep waited 480 min.
    static_jobs = {j["id"]: j for j in run("static")[-1]["jobs"]}
    assert static_jobs["r-explore"]["status"] == "pending"
    assert static_jobs["r-explore"]["progress"] == 0
    assert static_jobs["v-sweep"]["waited"] == 480


def test_reclaim_beats_the_fence_and_costs_less_than_it_saves():
    last = TRACE[-1]
    assert last.useful_gpu_minutes > _cf(last, "static").useful_gpu_minutes
    assert last.lost_gpu_minutes < last.useful_gpu_minutes - _cf(last, "static").useful_gpu_minutes
    assert last.owner_wait_minutes < _cf(last, "noreclaim").owner_wait_minutes


# --- what lights on the map --------------------------------------------------


def test_active_regions_follow_the_work():
    first = TRACE[0]
    assert {KIND[r] for r in first.active_regions} == {"controlplane", "department", "project"}
    for s in TRACE[1:]:
        kinds = {KIND[r] for r in s.active_regions}
        assert {"scheduler", "pool", "node"} <= kinds, s.step
        queues = {r for r in s.active_regions if KIND[r] == "queue"}
        assert queues == {f"queue-{j.project}" for j in _pending(s)}, s.step
    # Storage lights only where a checkpoint matters.
    lit = [s.phase for s in TRACE if "checkpoint-store" in s.active_regions]
    assert lit == ["return", "reclaim", "resume"]


def test_descriptions_quote_the_numbers_the_trace_carries():
    assert "200" in _one("reclaim").description
    assert "250" in _one("return").description and "225" in _one("return").description
    last = TRACE[-1].description
    for figure in ("20,312", "17,440", "7,520", "4,440", "2,872", "230"):
        assert figure in last, figure
    assert "illustrative" in last
