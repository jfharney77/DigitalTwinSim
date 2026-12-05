"""Graded labs (docs/LAB_PATTERN.md, future_enhancements/27): the shared
invariants, the reader's-scenario trace behind ``POST /api/schedule``, and
the scheduling facts each lab's lesson depends on staying true."""

from __future__ import annotations

import itertools

from fastapi.testclient import TestClient

import app.labs as labs_module
import app.presets as presets_module
from app.anatomy import ANATOMY
from app.engine import (
    POLICIES,
    POOL_GPUS,
    RUN_PHASES,
    run,
    scenario_quotas,
    scenario_run,
    scenario_summary,
    simulate,
    simulate_scenario,
)
from app.labs import (
    GAMING_ATTEMPTS,
    LABS,
    REFERENCE_SOLUTIONS,
    grade_scenario,
    measure,
)
from app.leveling import registry
from app.main import app as api
from app.models import WORKLOAD_IDS, Scenario
from app.presets import EXPLAINS
from twinkit.labs import PASS_FLOOR, Lab, grade
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_lab_invariants,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

CLIENT = TestClient(api)
PHASE_ORDER = ["open", "morning", "midday", "request", "settled", "evening", "close"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

GRID = [
    Scenario(policy=p, vision_quota=v, nlp_quota=n, sweep_checkpoint_minutes=k)
    for p, (v, n), k in itertools.product(
        POLICIES, ((12, 12), (20, 4), (0, 32), (12, 20), (16, 12), (4, 4)), (15, 45, 50),
    )
] + [Scenario(workloads=[]), Scenario(workloads=["v-sweep", "n-finetune"])]


def _metrics(sc: Scenario) -> dict[str, float]:
    return measure(sc, simulate_scenario(sc), scenario_summary(sc))


def _failed(lab_id: str, sc: Scenario) -> list[str]:
    return [c.id for c in grade_scenario(lab_id, sc).criteria if not c.passed]


# --- the shared invariants ---------------------------------------------------


def test_lab_invariants():
    assert_lab_invariants(
        LABS,
        grade_scenario,
        REFERENCE_SOLUTIONS,
        explain_ids=[e.id for e in EXPLAINS],
        registry=registry(),
        parse_start=Scenario.model_validate,
        gaming_attempts=GAMING_ATTEMPTS,
        module=labs_module,
    )


def test_there_are_three_labs_of_rising_difficulty():
    assert [lab.difficulty for lab in LABS] == [1, 2, 3]


def test_equations_are_the_explain_entries_verbatim():
    by_id = {e.id: e.equation for e in EXPLAINS}
    for lab in LABS:
        for c in lab.criteria:
            assert c.equation == by_id[c.explain_id], (lab.id, c.id)
        assert lab.objective.equation == by_id[lab.objective.explain_id]


def test_the_presets_module_is_pure():
    assert_engine_is_pure(presets_module)


def test_every_lab_has_a_zero_load_gaming_attempt():
    for lab in LABS:
        assert "zero load" in GAMING_ATTEMPTS[lab.id], lab.id


def test_every_metric_a_lab_names_is_measured():
    m = _metrics(Scenario())
    for lab in LABS:
        for c in lab.criteria:
            assert c.metric in m, (lab.id, c.id, c.metric)
        assert lab.objective.metric in m


# --- the reader's-scenario trace ---------------------------------------------


def test_the_default_scenario_is_the_happy_paths_day():
    """``Scenario()`` runs the same scheduler on the same demand as
    ``simulate()``: every table and counter agrees on every step. Only the
    prose, the phase names and the dwell differ."""
    skip = {"phase", "label", "description", "cycle_cost", "policy"}
    happy, mine = simulate(), simulate_scenario(Scenario())
    assert len(happy) == len(mine)
    for a, b in zip(happy, mine):
        da, db = a.model_dump(), b.model_dump()
        for key in da:
            if key not in skip:
                assert da[key] == db[key], (a.step, key)
    for policy in POLICIES:
        assert scenario_run(Scenario(), policy) == run(policy)


def test_scenario_traces_hold_the_trace_invariants():
    assert_trace_invariants(simulate_scenario(Scenario()), PROFILE)
    assert_deterministic(lambda: simulate_scenario(Scenario()))
    for sc in GRID:
        assert_trace_invariants(simulate_scenario(sc), PROFILE)
        assert [s.phase for s in simulate_scenario(sc)] == list(RUN_PHASES)


def test_the_ledgers_close_on_every_step_of_every_scenario():
    for sc in GRID:
        quotas = scenario_quotas(sc)
        assert sum(quotas.values()) == POOL_GPUS
        for s in simulate_scenario(sc):
            assert s.gpus_allocated + s.gpus_idle == POOL_GPUS
            assert s.gpus_allocated == sum(g.status != "idle" for g in s.gpus)
            for p in s.projects:
                assert p.quota == quotas[p.id]
                assert p.allocated == p.within_quota + p.over_quota
            unused = sum(p.unused_quota for p in s.projects)
            assert s.gpus_borrowed + s.gpus_idle == unused
            assert s.allocated_gpu_minutes + s.idle_gpu_minutes == POOL_GPUS * s.elapsed_minutes
            assert s.allocated_gpu_minutes == (
                s.useful_gpu_minutes + s.lost_gpu_minutes + s.terminating_gpu_minutes
            )
            # No GPU is bound to two workloads.
            owners = [g.index for g in s.gpus if g.job_id]
            assert len(owners) == len(set(owners))
            assert {c.policy for c in s.counterfactuals} == set(POLICIES) - {sc.policy}


def test_what_each_policy_cannot_do():
    for sc in GRID:
        peak_idle = max(s.gpus_idle_while_jobs_wait for s in simulate_scenario(sc))
        peak_broken = max(s.guarantees_violated for s in simulate_scenario(sc))
        if sc.policy == "reclaim":
            assert peak_broken == 0, sc
            # A non-preemptible workload runs only inside quota, so the idle
            # counter stays at 0 only where the quotas cover the two services.
            if sc.vision_quota >= 4 and sc.nlp_quota >= 2:
                assert peak_idle == 0, sc
        if sc.policy == "static":
            assert all(s.gpus_borrowed == 0 and s.evictions == 0 for s in simulate_scenario(sc))
        if sc.policy == "noreclaim":
            assert all(s.evictions == 0 for s in simulate_scenario(sc))


def test_scenario_prose_carries_no_number():
    """Prose is keyed to the time of day: the same words must be true
    whatever was configured, so a description may not quote a count."""
    a = simulate_scenario(Scenario())
    b = simulate_scenario(Scenario(policy="static", vision_quota=0, nlp_quota=32))
    assert [(s.label, s.description) for s in a] == [(s.label, s.description) for s in b]
    mine = {s.description for s in a}
    for variants in registry().values():
        if variants[3] in mine:
            for text in variants.values():
                assert not any(ch.isdigit() for ch in text), text
    assert not any(ch.isdigit() for s in a for ch in s.label)


def test_an_empty_day_still_plays():
    trace = simulate_scenario(Scenario(workloads=[]))
    assert len(trace) == len(RUN_PHASES)
    assert all(s.gpus_idle == POOL_GPUS and not s.jobs for s in trace)


def test_the_scenario_refuses_quotas_past_the_pool_and_unknown_workloads():
    for bad in (
        {"visionQuota": 20, "nlpQuota": 13},
        {"workloads": ["nope"]},
        {"workloads": ["v-sweep", "v-sweep"]},
        {"sweepCheckpointMinutes": 5},
        {"policy": "lottery"},
    ):
        assert CLIENT.post("/api/schedule", json=bad).status_code == 422, bad


# --- work -----------------------------------------------------------------------


def test_work_is_zero_at_idle_and_scales_with_what_runs():
    assert _metrics(Scenario(workloads=[]))["workGpus"] == 0
    full = _metrics(Scenario())
    thinner = _metrics(Scenario(workloads=[w for w in WORKLOAD_IDS if w != "v-sweep"]))
    assert 0 < thinner["workGpus"] < full["workGpus"]


def test_lost_and_stranded_work_is_not_work():
    kept, lost = _metrics(Scenario(sweep_checkpoint_minutes=50)), _metrics(Scenario())
    assert kept["lostGpuMinutes"] == 0 < lost["lostGpuMinutes"]
    assert kept["workGpus"] > lost["workGpus"]
    fenced = _metrics(Scenario(policy="static"))
    assert fenced["peakIdleWhileJobsWait"] > 0 and fenced["workGpus"] < lost["workGpus"]


# --- each lab's lesson stays true in the engine ------------------------------


def test_lab_one_turns_on_the_checkpoint_interval():
    lab = "lose-less-at-the-reclaim"
    assert _failed(lab, Scenario()) == ["little-lost"]
    # The sweep has run 250 minutes on 8 GPUs when it is told to stop.
    for interval in range(15, 121, 5):
        m = _metrics(Scenario(sweep_checkpoint_minutes=interval))
        assert m["lostGpuMinutes"] == (250 % interval) * 8, interval
        assert m["evictions"] == 1 and m["nlpWaitMinutes"] == 1
    assert grade_scenario(lab, Scenario(sweep_checkpoint_minutes=25)).score == 100
    edge = grade_scenario(lab, Scenario(sweep_checkpoint_minutes=60))
    assert edge.passed and edge.score == PASS_FLOOR


def test_lab_two_has_one_best_fence_and_run_ai_still_beats_it():
    lab = "draw-the-best-fence"
    assert _failed(lab, Scenario(policy="static")) == ["work"]
    best = max(
        (_metrics(Scenario(policy="static", vision_quota=v, nlp_quota=n))["workGpus"], v, n)
        for v in range(POOL_GPUS + 1) for n in range(POOL_GPUS + 1 - v)
    )
    ref = REFERENCE_SOLUTIONS[lab]
    assert best[1:] == (ref.vision_quota, ref.nlp_quota)
    assert grade_scenario(lab, ref).score == 100
    # The best fence still strands GPUs, and the trace's own policy does more.
    assert _metrics(ref)["peakIdleWhileJobsWait"] > 0
    assert _metrics(Scenario())["workGpus"] > best[0]
    assert _failed(lab, Scenario()) == ["fence-stays"]


def test_lab_three_needs_the_quota_and_the_checkpoint():
    lab = "guarantee-without-a-fence"
    start = Scenario.model_validate(LABS[2].start)
    assert _failed(lab, start) == ["nlp-served"]
    # The start loses nothing and evicts nobody: NLP simply has no claim.
    m = _metrics(start)
    assert m["evictions"] == 0 and m["peakGuaranteesViolated"] == 0
    # Quota for NLP alone: the reclaim now costs the stale checkpoint.
    assert _failed(lab, Scenario(vision_quota=12, nlp_quota=12)) == ["little-lost"]
    # The checkpoint alone does nothing for a request with no quota.
    assert _failed(lab, start.model_copy(update={"sweep_checkpoint_minutes": 50})) == ["nlp-served"]
    # Taking NLP's quota from Robotics makes Robotics the victim.
    starved = Scenario(vision_quota=20, nlp_quota=12, sweep_checkpoint_minutes=50)
    assert {"robotics-served", "one-eviction"} <= set(_failed(lab, starved))
    assert grade_scenario(lab, REFERENCE_SOLUTIONS[lab]).score == 100


# --- the wire ------------------------------------------------------------------


def test_grading_a_lab_needs_only_data():
    """A Lab dumped to JSON plus a metrics dict is the whole grading spec."""
    for lab in LABS:
        again = Lab.model_validate_json(lab.model_dump_json(by_alias=True))
        m = _metrics(REFERENCE_SOLUTIONS[lab.id])
        assert grade(again, m).model_dump() == grade(lab, m).model_dump()


def test_the_api_lists_labs_and_grades_them():
    listed = CLIENT.get("/api/labs").json()
    assert [l["id"] for l in listed] == [lab.id for lab in LABS]
    for lab in listed:
        start = CLIENT.post(f"/api/labs/{lab['id']}/grade", json=lab["start"]).json()
        assert start["passed"] is False and start["score"] < PASS_FLOOR
    assert CLIENT.post("/api/labs/nope/grade", json={}).status_code == 404


def test_no_solution_is_served():
    listed = CLIENT.get("/api/labs").json()
    assert "reference" not in CLIENT.get("/api/labs").text.lower()
    for lab in LABS:
        ref = REFERENCE_SOLUTIONS[lab.id].model_dump(by_alias=True)
        assert all(l["start"] != ref for l in listed)


def test_lab_prose_changes_with_the_level_and_numbers_do_not():
    by_level = {lv: CLIENT.get(f"/api/labs?level={lv}").json() for lv in (1, 3, 5)}
    for i, lab in enumerate(LABS):
        texts = {by_level[lv][i]["goal"]["statement"] for lv in (1, 3, 5)}
        assert len(texts) == 3, lab.id
        for lv in (1, 5):
            for a, b in zip(by_level[3][i]["criteria"], by_level[lv][i]["criteria"]):
                assert (a["threshold"], a["op"], a["metric"]) == (b["threshold"], b["op"], b["metric"])


def test_post_schedule_runs_the_readers_scenario():
    body = CLIENT.post("/api/schedule", json=LABS[1].start).json()
    assert body["inputs"] == LABS[1].start
    assert body["summary"]["policy"] == "static"
    assert max(s["gpusIdleWhileJobsWait"] for s in body["trace"]) > 0
    assert all(s["policy"] == "static" for s in body["trace"])
    assert_viz(body)
    squeezed = CLIENT.post("/api/schedule", json=LABS[2].start).json()
    assert [p["quota"] for p in squeezed["pool"]["projects"]] == [20, 4, 8]
    assert [p["quota"] for p in squeezed["trace"][0]["projects"]] == [20, 4, 8]
    plain = CLIENT.post("/api/schedule", json={}).json()
    assert plain["trace"][-1]["usefulGpuMinutes"] == simulate()[-1].useful_gpu_minutes
    novice = CLIENT.post("/api/schedule?level=1", json={}).json()
    assert novice["trace"][0]["description"] != plain["trace"][0]["description"]


def test_explain_entries_are_served_at_every_level():
    ids = [e.id for e in EXPLAINS]
    for lv in (1, 3, 5):
        assert [e["id"] for e in CLIENT.get(f"/api/explain?level={lv}").json()] == ids
