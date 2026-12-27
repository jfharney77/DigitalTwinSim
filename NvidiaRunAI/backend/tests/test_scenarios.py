"""The non-preemptible-over-quota scenario: the request that may not borrow.

What stays here is what must hold because the sweep was submitted
non-preemptible, and that adding the scenario left the happy path exactly
as it was.
"""

from __future__ import annotations

import hashlib
import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import app.scenarios as scenarios_module
from app.anatomy import ANATOMY
from app.engine import NON_PREEMPTIBLE_FROM, POOL_GPUS, POOL_INFO, QUOTAS, simulate
from app.leveling import leveled
from app.main import app as api
from app.models import ScheduleState
from app.scenarios import (
    DEFAULT_SCENARIO_ID,
    PHASE_ORDER,
    SCENARIO,
    SCENARIO_ID,
    SCENARIO_POOL,
    SCENARIOS,
    SWEEP,
    SWEEP_PRIORITY,
    simulate_non_preemptible,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
TRACE = simulate_non_preemptible()
HAPPY = simulate()
BY_CLOCK = {s.clock: s for s in TRACE}

# sha256 of the happy-path trace at each reading level, taken before the
# scenario was added (2026-12-04). Nothing about the failure may move these.
HAPPY_DIGESTS = {
    1: "314941c3d50e4a79830bf7ee24ed73a2b5a6a7e6277df06e83ca7af2785a268c",
    2: "d61f2fba04663de5fff9f4ac41477c75c50c08d5dc55bffc7a0468504dfb9bd8",
    3: "da0b8041466e5dc9f0a7bb292d0ac55613b449d215dd2ba6461cc113b0525375",
    4: "df93959abcf774e1ca91dcb694c5cc6df3cca56fb351f0f9eeef77196fbde637",
    5: "8baa9b6acc4f2b004b4c729b251c920763c376308eb132cf92942bde7b712cf0",
}


def _digest(trace, level: int) -> str:
    body = json.dumps(
        [leveled(s, level).model_dump(by_alias=True) for s in trace],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(body.encode()).hexdigest()


def _job(state, job_id: str = SWEEP):
    return next(j for j in state.jobs if j.id == job_id)


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_is_byte_identical():
    for level, digest in HAPPY_DIGESTS.items():
        assert _digest(simulate(), level) == digest, f"level {level}"


def test_the_happy_path_still_refuses_a_non_zero_hero_counter():
    """The scenario's state class relaxes one bound. The happy path's own
    class must not have been relaxed with it."""
    fields = HAPPY[0].model_dump()
    fields["gpus_idle_while_jobs_wait"] = 1
    with pytest.raises(ValidationError):
        ScheduleState(**fields)
    for s in HAPPY:
        assert type(s) is ScheduleState and s.gpus_idle_while_jobs_wait == 0


def test_the_default_request_is_the_happy_path():
    client = TestClient(api)
    plain = client.get("/api/schedule").json()
    named = client.get(f"/api/schedule?scenario={DEFAULT_SCENARIO_ID}").json()
    assert plain == named
    assert [s["phase"] for s in plain["trace"]] == [s.phase for s in HAPPY]
    assert plain["pool"] == POOL_INFO.model_dump(by_alias=True)


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(TRACE, PROFILE)
    assert_deterministic(simulate_non_preemptible)
    assert list(dict.fromkeys(s.phase for s in TRACE)) == PHASE_ORDER


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(scenarios_module, also_ban=("random",))


def test_only_the_sweeps_priority_differs_from_the_happy_day():
    happy = {j.id: j for j in HAPPY[-1].jobs}
    for j in TRACE[-1].jobs:
        if j.id == SWEEP:
            assert j.priority == SWEEP_PRIORITY >= NON_PREEMPTIBLE_FROM
            assert not j.preemptible and happy[j.id].preemptible
        else:
            assert (j.priority, j.preemptible) == (happy[j.id].priority, happy[j.id].preemptible)
        assert (j.gpus, j.project, j.category) == (
            happy[j.id].gpus, happy[j.id].project, happy[j.id].category
        )
    served = {j.id: j for j in SCENARIO_POOL.jobs}
    assert served[SWEEP].priority == SWEEP_PRIORITY and not served[SWEEP].preemptible


# --- what must hold because the request cannot be interrupted ----------------


def test_no_gpu_is_double_booked():
    """The scenario's invariant: one workload per GPU, and the GPU table and
    the workload table agree, on every step."""
    for s in TRACE:
        assert [g.index for g in s.gpus] == list(range(POOL_GPUS))
        held = [g for g in s.gpus if g.job_id is not None]
        assert len(held) == s.gpus_allocated
        per_job = {}
        for g in held:
            per_job[g.job_id] = per_job.get(g.job_id, 0) + 1
        running = {j.id: j.gpus for j in s.jobs if j.status in ("running", "terminating")}
        assert per_job == running, f"step {s.step}"
        assert s.gpus_allocated + s.gpus_idle == s.pool_gpus == POOL_GPUS


def test_a_non_preemptible_workload_never_holds_an_over_quota_gpu():
    """NVIDIA's rule, and the reason the sweep waits."""
    for s in TRACE:
        by_id = {j.id: j for j in s.jobs}
        for g in s.gpus:
            if g.over_quota:
                assert by_id[g.job_id].preemptible, f"step {s.step}, GPU {g.index}"
        vision = next(p for p in s.projects if p.id == "vision")
        assert vision.over_quota == 0 and vision.allocated <= QUOTAS["vision"]


def test_the_sweep_waits_beside_idle_gpus_and_the_wait_is_measured():
    """The failure itself: the hero counter leaves 0 and says by how much."""
    assert [s.gpus_idle_while_jobs_wait for s in TRACE] == [0, 0, 8, 8, 0, 0, 0]
    ten, eleven, two = BY_CLOCK["10:00"], BY_CLOCK["11:00"], BY_CLOCK["14:10"]
    assert _job(ten).status == _job(eleven).status == _job(two).status == "pending"
    assert not _job(ten).entitled, "the sweep is over quota, not owed anything"
    assert ten.gpus_idle == 14 and eleven.gpus_idle == 8
    assert [_job(s).waited_minutes for s in TRACE] == [0, 0, 0, 60, 250, 480, 480]
    # 8 GPUs idle beside it for 250 minutes: the 2,000 GPU-minutes the copy quotes.
    idle_beside = sum(
        a.gpus_idle_while_jobs_wait * (b.elapsed_minutes - a.elapsed_minutes)
        for a, b in zip(TRACE, TRACE[1:])
    )
    assert idle_beside == 2_000


def test_an_interruptible_request_over_quota_borrows_at_the_same_moment():
    eleven = BY_CLOCK["11:00"]
    explore = _job(eleven, "r-explore")
    assert explore.status == "running" and explore.preemptible
    assert eleven.gpus_borrowed == 2
    assert _job(eleven).status == "pending"


def test_the_owner_never_waits_and_nothing_is_evicted():
    """What the rule buys: every in-quota request starts at once."""
    for s in TRACE:
        assert s.guarantees_violated == 0
        assert s.owner_wait_minutes == 0
        assert s.evictions == 0 and s.lost_gpu_minutes == 0
        assert s.gpus_terminating == 0
    two = BY_CLOCK["14:10"]
    finetune = _job(two, "n-finetune")
    assert finetune.status == "running" and finetune.waited_minutes == 0
    assert two.gpus_allocated == POOL_GPUS


def test_the_sweep_is_admitted_inside_quota_once_it_fits():
    six = BY_CLOCK["18:00"]
    assert _job(six).status == "running" and _job(six).progress_minutes == 0
    assert not any(g.over_quota for g in six.gpus if g.job_id == SWEEP)
    assert _job(TRACE[-1]).progress_minutes == 120


def test_the_gpu_minute_ledger_still_closes():
    for s in TRACE:
        assert s.allocated_gpu_minutes + s.idle_gpu_minutes == POOL_GPUS * s.elapsed_minutes
        assert s.terminating_gpu_minutes == 0
        assert s.allocated_gpu_minutes == s.useful_gpu_minutes + s.lost_gpu_minutes


def test_the_numbers_the_copy_quotes_against_the_main_trace():
    last, happy_last = TRACE[-1], HAPPY[-1]
    assert last.clock == happy_last.clock == "20:00"
    assert last.useful_gpu_minutes == 18_520
    assert happy_last.useful_gpu_minutes == 20_312
    static = next(c for c in last.counterfactuals if c.policy == "static")
    assert static.useful_gpu_minutes == 17_440
    assert _job(happy_last).progress_minutes == 345
    assert happy_last.lost_gpu_minutes == 200
    resumed = next(s for s in HAPPY if s.clock == "18:00")
    assert _job(resumed).checkpointed_minutes == 225


# --- the API -----------------------------------------------------------------


def test_the_scenario_is_listed_and_served():
    client = TestClient(api)
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [DEFAULT_SCENARIO_ID, SCENARIO_ID]
    assert listed == [s.model_dump(by_alias=True) for s in SCENARIOS]
    for level in (1, 3, 5):
        r = client.get(f"/api/schedule?scenario={SCENARIO_ID}&level={level}")
        assert r.status_code == 200
    body = client.get(f"/api/schedule?scenario={SCENARIO_ID}").json()
    assert [s["gpusIdleWhileJobsWait"] for s in body["trace"]] == [0, 0, 8, 8, 0, 0, 0]
    sweep = next(j for j in body["pool"]["jobs"] if j["id"] == SWEEP)
    assert sweep["priority"] == 125 and sweep["preemptible"] is False


def test_an_unknown_scenario_is_a_404():
    client = TestClient(api)
    assert client.get("/api/schedule?scenario=no-such-thing").status_code == 404


def test_the_scenario_says_what_is_sourced_and_cites_only_read_sources():
    assert "twin's reading" in SCENARIO.basis
    assert "NVIDIA" in SCENARIO.basis
    known = {s.url for s in ANATOMY.sources}
    assert SCENARIO.sources and {s.url for s in SCENARIO.sources} <= known


def test_the_prose_is_leveled_and_the_levels_differ():
    for s in TRACE:
        novice = leveled(s, 1).description
        expert = leveled(s, 5).description
        assert novice != s.description != expert
        assert len(novice) > len(expert), f"step {s.step}"
