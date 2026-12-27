"""The day with checkpoint intervals set from the interruption rate
(DCI-104): the default trace is untouched, every interval is the formula's
for the workload's current state, the GPU-minute ledger closes with its new
term, and everything the page states as an estimate is served as one."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import checkpoint_day as day
from app.anatomy import ANATOMY
from app.checkpointing import optimal_interval, waste_rate, whole_minutes
from app.engine import (
    PHASES,
    POLICIES,
    POOL_GPUS,
    interrupt_mean_minutes,
    over_quota_gpus,
    run,
    simulate,
)
from app.leveling import leveled
from app.main import app
from app.tour import TOUR_RESPONSE
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=list(PHASES), anatomy=ANATOMY)
FIXED = simulate()
YOUNG = day.simulate_checkpointing()
MODEL = day.checkpoint_model()
client = TestClient(app)

#: Slider positions, both ends of the route's range, and both sides of the
#: switch to Daly's interval (a 2-minute write: above a 20-minute mean).
MEANS = (*day.BORROW_MEAN_CHOICES, day.BORROW_MEAN_MIN, 19, 20, 21, day.BORROW_MEAN_MAX)


def _job(state, job_id):
    return next(j for j in state.jobs if j.id == job_id)


# --- the default day is untouched --------------------------------------------


def test_the_default_run_carries_no_checkpoint_state():
    for policy in POLICIES:
        for snap in run(policy):
            for job in snap["jobs"]:
                assert not {"saved", "writing", "writes", "write_minutes", "quota_state"} & set(job)


def test_the_default_trace_still_loses_200_at_fixed_intervals():
    last = FIXED[-1]
    assert last.lost_gpu_minutes == 200
    assert last.useful_gpu_minutes == 20_312
    assert _job(FIXED[5], "v-sweep").checkpoint_interval_minutes == 45
    assert "checkpointingGpuMinutes" not in last.model_dump(by_alias=True)
    body = client.get("/api/schedule").json()
    assert "checkpointing" not in body
    assert "wasteRate" not in body["trace"][5]["jobs"][4]


# --- the trace is a trace ----------------------------------------------------


def test_trace_invariants_and_purity():
    assert_trace_invariants(day.simulate_checkpointing(), PROFILE)
    assert_deterministic(day.simulate_checkpointing)
    assert_engine_is_pure(day)


def test_the_schedule_is_the_same_day():
    """Same steps, clocks, phases and GPU table up to the evening; the hero
    counters stay 0 (the model would refuse anything else)."""
    assert len(YOUNG) == len(FIXED)
    for a, b in zip(FIXED, YOUNG):
        assert (a.step, a.clock, a.phase, a.label) == (b.step, b.clock, b.phase, b.label)
        assert b.gpus_idle_while_jobs_wait == 0 and b.guarantees_violated == 0
    for a, b in zip(FIXED[:-1], YOUNG[:-1]):
        assert a.gpus == b.gpus
        assert a.active_regions == b.active_regions


@pytest.mark.parametrize("mean", MEANS)
def test_the_hero_counters_hold_at_every_borrow_mean(mean):
    trace = day.simulate_checkpointing(mean)
    assert_trace_invariants(trace, PROFILE)
    assert all(s.evictions <= 1 for s in trace)
    assert trace[-1].evictions == 1


# --- the pinned day ----------------------------------------------------------


def test_the_sweep_borrows_at_32_minutes_and_loses_96():
    start, told, gone = YOUNG[3], YOUNG[5], YOUNG[6]
    sweep = _job(start, "v-sweep")
    assert sweep.quota_state == "borrowing"
    assert sweep.interrupt_mean_minutes == 250
    assert sweep.checkpoint_interval_minutes == 32
    assert sweep.periodic_writes
    assert sweep.waste_rate == pytest.approx(waste_rate(32, 2, 250), abs=1e-6)
    sweep = _job(told, "v-sweep")
    assert sweep.status == "terminating"
    # 250 minutes on its GPUs: 7 writes of 2 minutes, 236 of work, 224 saved.
    assert told.elapsed_minutes - start.elapsed_minutes == 250
    assert (sweep.checkpoint_writes, sweep.progress_minutes, sweep.checkpointed_minutes) == (7, 236, 224)
    assert sweep.checkpointing_gpu_minutes == 7 * 2 * 8 == 112
    assert sweep.checkpoint_interval_minutes == 32  # told to stop: still its settings
    sweep = _job(gone, "v-sweep")
    assert sweep.status == "pending"
    assert sweep.progress_minutes == sweep.checkpointed_minutes == 224
    assert sweep.lost_gpu_minutes == 12 * 8 == 96
    assert gone.lost_gpu_minutes == 96 and FIXED[6].lost_gpu_minutes == 200
    assert sweep.quota_state is None and sweep.checkpoint_interval_minutes is None


def test_the_interval_switches_when_the_sweep_resumes_inside_quota():
    sweep = _job(YOUNG[7], "v-sweep")
    assert YOUNG[7].clock == "18:00" and sweep.status == "running"
    assert sweep.quota_state == "inquota"
    assert sweep.interrupt_mean_minutes == 50_000 * 60 / 8
    # Young's interval is 1,225 minutes; 676 of work are left, so it is
    # capped there and nothing more is written.
    assert whole_minutes(optimal_interval(2, sweep.interrupt_mean_minutes)) == 1225
    assert sweep.checkpoint_interval_minutes == 900 - 224 == 676
    assert not sweep.periodic_writes
    assert _job(YOUNG[8], "v-sweep").checkpoint_writes == 7


def test_in_quota_training_writes_nothing_and_borrowers_pay():
    last = YOUNG[-1]
    for job in last.jobs:
        if job.id in ("v-sweep", "r-explore"):
            continue
        assert job.checkpoint_writes == 0 and job.checkpointing_gpu_minutes == 0, job.id
    explore = _job(last, "r-explore")
    # It borrows all day, so it writes all day, and is not done at 20:00 as
    # it is when writes are free.
    assert explore.quota_state == "borrowing" and explore.status == "running"
    assert (explore.checkpoint_writes, explore.progress_minutes) == (15, 510)
    assert _job(FIXED[-1], "r-explore").status == "done"
    assert last.checkpointing_gpu_minutes == 112 + 15 * 2 * 2 == 172
    assert last.useful_gpu_minutes == 20_244


# --- acceptance: the interval is the formula's, on every step ----------------


@pytest.mark.parametrize("mean", MEANS)
@pytest.mark.parametrize("policy", POLICIES)
def test_every_interval_is_the_optimum_for_the_workloads_state(policy, mean):
    cfg = day.config(mean)
    snaps = run(policy, checkpointing=cfg)
    entered: dict[str, tuple[str, int]] = {}  # job -> (state, work left on entry)
    changes = 0
    for snap in snaps:
        for job in snap["jobs"]:
            if job["work"] is None:
                assert job["interval"] is None
                continue
            if job["status"] not in ("running", "terminating"):
                assert job["interval"] is None and job["quota_state"] is None
                entered.pop(job["id"], None)
                continue
            state = job["quota_state"]
            assert state in ("borrowing", "inquota")
            if job["status"] == "running":
                over = over_quota_gpus(snap["jobs"])[job["id"]] > 0
                assert state == ("borrowing" if over else "inquota"), (snap["now"], job["id"])
            if entered.get(job["id"], (None, 0))[0] != state:
                # The step its quota status changes: recomputed here.
                changes += job["id"] in entered
                entered[job["id"]] = (state, job["work"] - job["progress"])
            left = entered[job["id"]][1]
            mean_here = interrupt_mean_minutes(state, job["gpus"], cfg)
            tau = whole_minutes(optimal_interval(cfg["delta"], mean_here))
            assert job["mean"] == mean_here
            assert job["interval"] == min(tau, left), (snap["now"], job["id"])
            assert job["periodic"] == (tau < left)
    if policy == "noreclaim":
        # The sweep crosses its quota line while it runs, at 18:00.
        assert changes >= 1


def test_the_interval_changes_on_the_step_the_quota_status_changes():
    """Without reclaim the sweep is never evicted: it is borrowing until
    Vision's other job finishes at 18:00 and inside quota from that step."""
    snaps = run("noreclaim", checkpointing=day.config())
    sweep = [next(j for j in s["jobs"] if j["id"] == "v-sweep") for s in snaps]
    states = [j["quota_state"] for j in sweep]
    assert states == [None, None, None, "borrowing", "borrowing", "borrowing", "borrowing", "inquota", "inquota"]
    assert [j["interval"] for j in sweep[3:7]] == [32] * 4
    assert sweep[7]["interval"] == 900 - sweep[7]["progress"] and not sweep[7]["periodic"]
    assert sweep[7]["evictions"] == 0


def test_the_served_rows_agree_with_the_run():
    for state, snap in zip(YOUNG, day.runs_for()["reclaim"]):
        for row, job in zip(state.jobs, snap["jobs"]):
            assert row.checkpoint_interval_minutes == job["interval"]
            assert row.checkpoint_writes == job.get("writes", 0)
            if row.waste_rate is not None:
                delta = 2 if row.periodic_writes else 0
                assert row.waste_rate == pytest.approx(
                    waste_rate(row.checkpoint_interval_minutes, delta, row.interrupt_mean_minutes),
                    abs=1e-6,
                )


# --- acceptance: the ledger closes with the new term -------------------------


@pytest.mark.parametrize("mean", MEANS)
def test_the_gpu_minute_ledger_closes_with_the_checkpointing_term(mean):
    trace = day.simulate_checkpointing(mean)
    for s in trace:
        assert s.allocated_gpu_minutes + s.idle_gpu_minutes == POOL_GPUS * s.elapsed_minutes
        assert s.useful_gpu_minutes == sum(j.gpus * j.progress_minutes for j in s.jobs)
        assert s.lost_gpu_minutes == sum(j.lost_gpu_minutes for j in s.jobs)
        assert s.checkpointing_gpu_minutes == sum(j.checkpointing_gpu_minutes for j in s.jobs)
        assert s.allocated_gpu_minutes == (
            s.useful_gpu_minutes + s.lost_gpu_minutes
            + s.terminating_gpu_minutes + s.checkpointing_gpu_minutes
        ), s.step
    # Interval by interval: what was held over each interval went to exactly
    # one of the four terms.
    for a, b in zip(trace, trace[1:]):
        dt = b.elapsed_minutes - a.elapsed_minutes
        held = a.gpus_allocated * dt
        assert b.allocated_gpu_minutes - a.allocated_gpu_minutes == held
        assert held == (
            (b.useful_gpu_minutes - a.useful_gpu_minutes)
            + (b.lost_gpu_minutes - a.lost_gpu_minutes)
            + (b.terminating_gpu_minutes - a.terminating_gpu_minutes)
            + (b.checkpointing_gpu_minutes - a.checkpointing_gpu_minutes)
        ), b.step
        assert b.checkpointing_gpu_minutes >= a.checkpointing_gpu_minutes


def test_the_ledger_identity_holds_under_both_checkpoint_policies_and_all_three_schedulers():
    for cfg in (None, day.config()):
        for policy in POLICIES:
            previous = None
            for snap in run(policy, checkpointing=cfg):
                jobs, ledger = snap["jobs"], snap["ledger"]
                terms = (
                    sum(j["gpus"] * j["progress"] for j in jobs),
                    sum(j["lost"] for j in jobs),
                    ledger["terminating"],
                    sum(j["gpus"] * j.get("write_minutes", 0) for j in jobs),
                )
                assert ledger["allocated"] == sum(terms), (policy, snap["now"])
                if cfg is None:
                    assert terms[3] == 0  # fixed: writes are free
                if previous:
                    assert ledger["allocated"] - previous[0] == sum(terms) - previous[1]
                previous = (ledger["allocated"], sum(terms))


def test_the_counterfactual_rows_carry_their_own_writing():
    runs = day.runs_for()
    for i, state in enumerate(YOUNG):
        for row in state.counterfactuals:
            jobs = runs[row.policy][i]["jobs"]
            assert row.checkpointing_gpu_minutes == sum(
                j["gpus"] * j.get("write_minutes", 0) for j in jobs
            )
    last = {c.policy: c for c in YOUNG[-1].counterfactuals}
    assert last["static"].checkpointing_gpu_minutes == 0  # a fence: nobody borrows
    assert last["noreclaim"].checkpointing_gpu_minutes > YOUNG[-1].checkpointing_gpu_minutes


# --- acceptance: the estimates are stated as estimates -----------------------


def test_the_three_inputs_are_served_as_estimates_with_units():
    by_id = {e.id: e for e in MODEL.estimates}
    assert set(by_id) == {"write-minutes", "borrow-mean", "gpu-mtbf"}
    assert (by_id["write-minutes"].value, by_id["write-minutes"].unit) == (2, "min")
    assert (by_id["borrow-mean"].value, by_id["borrow-mean"].unit) == (250, "min")
    assert (by_id["gpu-mtbf"].value, by_id["gpu-mtbf"].unit) == (50_000, "h")
    for e in MODEL.estimates:
        assert e.basis.startswith("Estimate"), e.id
    assert "1 reclaim" in by_id["borrow-mean"].basis
    assert MODEL.caveats[0].startswith("The day contains 1 reclaim")
    assert any("fix the interval at launch" in c for c in MODEL.caveats)


def test_the_default_borrow_mean_is_the_days_own_single_reclaim():
    assert MODEL.reclaims_observed == 1 == FIXED[-1].evictions
    assert MODEL.borrowed_minutes_before_reclaim == day.DEFAULT_BORROW_MEAN_MINUTES == 250
    assert FIXED[5].elapsed_minutes - FIXED[3].elapsed_minutes == 250
    assert day.DEFAULT_BORROW_MEAN_MINUTES in day.BORROW_MEAN_CHOICES


def test_the_gpu_failure_interval_is_physics_ai_factorys():
    """Copied by value; this keeps the two equal until the cross-twin fact
    registry carries the pair."""
    theirs = Path(__file__).resolve().parents[3] / "PhysicsAIFactory/backend/app/models.py"
    if not theirs.exists():
        pytest.skip("PhysicsAIFactory is not in this checkout")
    found = re.search(r"gpu_mtbf_h: float = Field\((\d+)", theirs.read_text(encoding="utf-8"))
    assert found and int(found.group(1)) == day.GPU_MTBF_HOURS


def test_the_model_is_the_specs_table_and_the_days_draw():
    assert MODEL.habit_minutes == [45, 60]
    rows = {(r.quota_state, r.gpus): r for r in MODEL.rows}
    assert set(rows) == {("borrowing", 8), ("inquota", 8), ("inquota", 4), ("inquota", 2)}
    b = rows[("borrowing", 8)]
    assert b.optimal_interval_minutes == 31.6
    assert [round(w, 3) for w in b.waste_at_habits] == [0.134, 0.153]
    assert round(b.waste_at_optimum, 3) == 0.126
    q = rows[("inquota", 8)]
    assert q.optimal_interval_minutes == pytest.approx(1224.7)
    assert [round(w, 3) for w in q.waste_at_habits] == [0.045, 0.033]
    assert round(q.waste_at_optimum, 4) == 0.0033
    assert (MODEL.borrower_interval_minutes, MODEL.expected_loss_minutes) == (32, 16)
    assert (MODEL.fixed_interval_minutes, MODEL.fixed_expected_loss_minutes) == (45, 22.5)
    assert MODEL.lost_gpu_minutes == YOUNG[-1].lost_gpu_minutes == 96
    assert MODEL.checkpointing_gpu_minutes == YOUNG[-1].checkpointing_gpu_minutes == 172
    assert MODEL.fixed_lost_gpu_minutes == FIXED[-1].lost_gpu_minutes == 200


def test_a_short_borrow_mean_switches_to_dalys_interval():
    model = day.checkpoint_model(day.BORROW_MEAN_MIN)
    assert model.rows[0].approximation == "daly"
    assert model.borrower_interval_minutes == 5
    assert _job(day.simulate_checkpointing(day.BORROW_MEAN_MIN)[3], "v-sweep").checkpoint_interval_minutes == 5
    assert "Daly's" in day.simulate_checkpointing(day.BORROW_MEAN_MIN)[3].description
    # No slider position reaches the switch.
    for mean in day.BORROW_MEAN_CHOICES:
        assert day.checkpoint_model(mean).rows[0].approximation == "young"


# --- the prose ---------------------------------------------------------------


@pytest.mark.parametrize("mean", (60, 250, 960))
def test_descriptions_quote_the_numbers_the_trace_carries(mean):
    trace = day.simulate_checkpointing(mean)
    tau = _job(trace[3], "v-sweep").checkpoint_interval_minutes
    told, gone, last = _job(trace[5], "v-sweep"), _job(trace[6], "v-sweep"), trace[-1]
    for level in (1, 3, 5):
        text = [leveled(s, level).description for s in trace]
        assert f"{tau} min" in text[3]
        assert str(told.progress_minutes) in text[5] and str(told.checkpointed_minutes) in text[5]
        assert f"{gone.lost_gpu_minutes:,}" in text[6]
        assert f"{trace[7].jobs[4].checkpoint_interval_minutes}" in text[7]
        for figure in (last.useful_gpu_minutes, last.lost_gpu_minutes, last.checkpointing_gpu_minutes):
            assert f"{figure:,}" in text[8]
    standard = [s.description for s in trace]
    assert "estimates" in standard[3] and "estimates" in standard[8]
    assert "one draw" in standard[6]
    assert "one reclaim" in standard[8]
    assert "some stacks fix it at launch" in standard[7]
    # Steps that say nothing about checkpoints keep the default day's words.
    for i in (0, 1, 2, 4):
        assert trace[i].description == FIXED[i].description


def test_the_new_prose_is_levelled_and_the_scale_runs_the_right_way():
    for i in (3, 5, 6, 7, 8):
        novice = leveled(YOUNG[i], 1).description
        standard = leveled(YOUNG[i], 3).description
        expert = leveled(YOUNG[i], 5).description
        assert len({novice, standard, expert}) == 3
        assert len(novice) > len(expert) and len(standard) > len(expert)
        assert standard == YOUNG[i].description


# --- the route ---------------------------------------------------------------


def test_the_route_serves_the_day_and_the_model():
    r = client.get("/api/checkpointing")
    assert r.status_code == 200
    body = r.json()
    assert len(body["trace"]) == 9
    assert body["checkpointing"]["policy"] == "young"
    assert body["checkpointing"]["borrowMeanMinutes"] == 250
    sweep = body["trace"][3]["jobs"][4]
    assert (sweep["id"], sweep["quotaState"], sweep["checkpointIntervalMinutes"]) == ("v-sweep", "borrowing", 32)
    assert body["trace"][8]["checkpointingGpuMinutes"] == 172
    assert body["trace"][8]["counterfactuals"][0]["checkpointingGpuMinutes"] == 0


def test_the_route_takes_the_slider_and_refuses_what_is_outside_it():
    for mean in day.BORROW_MEAN_CHOICES:
        body = client.get("/api/checkpointing", params={"borrow_mean": mean, "level": 1}).json()
        assert body["checkpointing"]["borrowMeanMinutes"] == mean
    assert client.get("/api/checkpointing", params={"borrow_mean": 9}).status_code == 422
    assert client.get("/api/checkpointing", params={"borrow_mean": 1441}).status_code == 422


def test_the_static_site_bakes_every_slider_position():
    import json

    static = json.loads(
        (Path(__file__).resolve().parents[2] / "frontend/static.json").read_text(encoding="utf-8")
    )
    assert static["params"]["borrow_mean"] == [str(m) for m in day.BORROW_MEAN_CHOICES]


# --- the tour beat -----------------------------------------------------------


def test_the_tour_gives_the_expected_figures_and_calls_the_day_one_draw():
    steps = {s.id: s for s in TOUR_RESPONSE.tour.steps}
    order = list(steps)
    beat = steps["how-often-to-save"]
    assert order[order.index("how-often-to-save") - 1] == "lost-since-the-checkpoint"
    assert FIXED[beat.trace_cursor].phase == "reclaim"
    for figure in ("32 minutes", "16 minutes", "22.5", "96 GPU-minutes", "200", "20.4 hours"):
        assert figure in beat.script, figure
    assert "one draw" in beat.script
    assert "estimates" in beat.script
    assert len(leveled(beat, 1).script) > len(leveled(beat, 5).script)


def test_the_pages_slider_is_the_same_list():
    source = (Path(__file__).resolve().parents[2] / "frontend/src/api.ts").read_text(encoding="utf-8")
    found = re.search(r"BORROW_MEAN_CHOICES = \[([\d, ]+)\]", source)
    assert found and tuple(int(v) for v in found.group(1).split(",")) == day.BORROW_MEAN_CHOICES
    assert f"DEFAULT_BORROW_MEAN = {day.DEFAULT_BORROW_MEAN_MINUTES};" in source
