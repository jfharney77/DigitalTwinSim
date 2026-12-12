"""The same day with checkpoint intervals set from the interruption rate
(DCI-104). Pure, like the engine: no FastAPI, no IO, no clock.

The default day (``engine.simulate``) gives every training workload a fixed
interval and charges nothing for a write. Here a write takes
``CHECKPOINT_WRITE_MINUTES`` of the workload's own time, and each training
workload sets its interval from how often it expects to be interrupted
(``app/checkpointing.py``):

* **borrowing**, while any of its GPUs is over quota: a reclaim can come at
  any moment, at a mean interval of ``borrow_mean`` minutes;
* **inquota**: only hardware interrupts it, at ``GPU_MTBF_HOURS`` per GPU
  divided by its GPUs.

The scheduler is the engine's own (``engine.run`` with ``checkpointing``),
on the same demand and the same ticks, and the other two policies ride
beside it as before. The GPU-minute ledger gains one term and still holds
with no tolerance:

    allocated == useful + lost + terminating + checkpointing

Three inputs are estimates and are served as such (``CheckpointModel``): the
write time, the borrower's mean time to a reclaim, and the GPU failure
interval. The day contains one reclaim, so the lost work it shows is one
draw; what an interval sets is the expected loss, half an interval per
interruption.
"""

from __future__ import annotations

from .checkpointing import (
    approximation_for,
    optimal_interval,
    waste_rate,
    whole_minutes,
)
from .engine import (
    POLICIES,
    SWEEP_ID,
    _DEMAND,
    _copy,
    build_trace,
    interrupt_mean_minutes,
    run,
)
from .leveling import L
from .models import (
    CheckpointEstimate,
    CheckpointJobState,
    CheckpointModel,
    CheckpointPolicyCounters,
    CheckpointScheduleState,
    IntervalRow,
)

# --- the constants -----------------------------------------------------------

#: Minutes one checkpoint write takes, during which the workload does no
#: work. An estimate chosen for this twin; no source was read for it. Real
#: writes run from seconds to many minutes with the model's size and the
#: storage behind it.
CHECKPOINT_WRITE_MINUTES = 2

#: Mean minutes a borrower runs before it is reclaimed. An estimate from one
#: event: the default day reclaims once, after the sweep has run 250 minutes
#: over quota (``tests/test_checkpoint_day.py`` re-reads that from the
#: trace). Real reclaim rates follow the owners' demand.
DEFAULT_BORROW_MEAN_MINUTES = 250

#: Hours between failures of one GPU. Copied by value from
#: ``PhysicsAIFactory/backend/app/models.py`` (``gpu_mtbf_h``, default
#: 50,000), where it is illustrative. A test keeps the two equal.
GPU_MTBF_HOURS = 50_000

#: The positions of the page's slider. The route takes any whole number of
#: minutes from ``BORROW_MEAN_MIN`` to ``BORROW_MEAN_MAX``.
BORROW_MEAN_CHOICES = (30, 60, 120, 250, 480, 960)
BORROW_MEAN_MIN = 10
BORROW_MEAN_MAX = 1440

EXPLORE_ID = "r-explore"
TRAIN_ID = "v-train"

#: The fixed intervals of the default day, shortest first.
HABIT_MINUTES = tuple(sorted({k for *_, k in _DEMAND if k is not None}))
SWEEP_HABIT_MINUTES = next(k for i, *_, k in _DEMAND if i == SWEEP_ID)
SWEEP_GPUS = next(d[4] for d in _DEMAND if d[0] == SWEEP_ID)


def config(borrow_mean: int = DEFAULT_BORROW_MEAN_MINUTES) -> dict:
    """What ``engine.run`` takes as ``checkpointing``."""
    return dict(
        delta=CHECKPOINT_WRITE_MINUTES,
        borrow_mean=borrow_mean,
        gpu_mtbf_hours=GPU_MTBF_HOURS,
    )


def runs_for(borrow_mean: int = DEFAULT_BORROW_MEAN_MINUTES) -> dict[str, list[dict]]:
    cfg = config(borrow_mean)
    return {policy: run(policy, checkpointing=cfg) for policy in POLICIES}


# --- the trace ---------------------------------------------------------------


def _writing(jobs: list[dict]) -> int:
    return sum(j["gpus"] * j.get("write_minutes", 0) for j in jobs)


def _job_extras(job: dict, delta: int) -> dict:
    holding = job["work"] is not None and job["status"] in ("running", "terminating")
    rate = None
    if holding:
        rate = round(
            waste_rate(job["interval"], delta if job["periodic"] else 0, job["mean"]), 6
        )
    return dict(
        quota_state=job["quota_state"] if holding else None,
        interrupt_mean_minutes=job["mean"] if holding else None,
        periodic_writes=bool(holding and job["periodic"]),
        waste_rate=rate,
        checkpoint_writes=job.get("writes", 0),
        checkpointing_gpu_minutes=job["gpus"] * job.get("write_minutes", 0),
    )


def simulate_checkpointing(
    borrow_mean: int = DEFAULT_BORROW_MEAN_MINUTES,
) -> list[CheckpointScheduleState]:
    """The day under ``checkpoint_policy = "young"``. Pure and deterministic."""
    runs = runs_for(borrow_mean)
    base = build_trace(runs, _young_copy(runs, borrow_mean))
    trace: list[CheckpointScheduleState] = []
    for i, state in enumerate(base):
        snap = runs["reclaim"][i]
        data = state.model_dump()
        data["jobs"] = [
            {**row, **_job_extras(job, CHECKPOINT_WRITE_MINUTES)}
            for row, job in zip(data["jobs"], snap["jobs"])
        ]
        others = [p for p in POLICIES if p != "reclaim"]
        data["counterfactuals"] = [
            CheckpointPolicyCounters(
                **row, checkpointing_gpu_minutes=_writing(runs[policy][i]["jobs"])
            )
            for row, policy in zip(data["counterfactuals"], others)
        ]
        trace.append(CheckpointScheduleState(
            **data, checkpointing_gpu_minutes=_writing(snap["jobs"])
        ))
    return trace


# --- the model beside the trace ----------------------------------------------


def _row(quota_state: str, gpus: int, borrow_mean: int) -> IntervalRow:
    delta = CHECKPOINT_WRITE_MINUTES
    mean = interrupt_mean_minutes(quota_state, gpus, config(borrow_mean))
    tau = optimal_interval(delta, mean)
    return IntervalRow(
        quota_state=quota_state,
        gpus=gpus,
        interrupt_mean_minutes=mean,
        approximation=approximation_for(delta, mean),
        optimal_interval_minutes=round(tau, 1),
        waste_at_habits=[round(waste_rate(h, delta, mean), 6) for h in HABIT_MINUTES],
        waste_at_optimum=round(waste_rate(tau, delta, mean), 6),
    )


def _fixed_day() -> tuple[int, int, int]:
    """(reclaims, minutes the reclaimed workload ran over quota, GPU-minutes
    lost) in the default day, read from its own run."""
    snaps = run("reclaim")
    last = {j["id"]: j for j in snaps[-1]["jobs"]}
    reclaims = sum(j["evictions"] for j in last.values())
    told = next(s for s in snaps if any(j["status"] == "terminating" for j in s["jobs"]))
    victim = next(j for j in told["jobs"] if j["status"] == "terminating")
    return reclaims, told["now"] - victim["started"], sum(j["lost"] for j in last.values())


def checkpoint_model(borrow_mean: int = DEFAULT_BORROW_MEAN_MINUTES) -> CheckpointModel:
    delta = CHECKPOINT_WRITE_MINUTES
    last = runs_for(borrow_mean)["reclaim"][-1]["jobs"]
    reclaims, borrowed_minutes, fixed_lost = _fixed_day()
    tau = whole_minutes(optimal_interval(delta, borrow_mean))
    sizes = sorted({d[4] for d in _DEMAND if d[6] is not None}, reverse=True)
    return CheckpointModel(
        write_minutes=delta,
        borrow_mean_minutes=borrow_mean,
        gpu_mtbf_hours=GPU_MTBF_HOURS,
        reclaims_observed=reclaims,
        borrowed_minutes_before_reclaim=borrowed_minutes,
        estimates=[
            CheckpointEstimate(
                id="write-minutes", symbol="δ", name="Time to write one checkpoint",
                value=delta, unit="min",
                basis=(
                    "Estimate chosen for this twin. No measured figure was read "
                    "for it; real writes take from seconds to many minutes."
                ),
            ),
            CheckpointEstimate(
                id="borrow-mean", symbol="M_b",
                name="Mean time a borrower runs before a reclaim",
                value=borrow_mean, unit="min",
                basis=(
                    f"Estimate. The default of {DEFAULT_BORROW_MEAN_MINUTES} "
                    f"minutes is this day's own figure, from "
                    f"{reclaims} reclaim after {borrowed_minutes} minutes over "
                    "quota. One event is weak evidence, so the slider changes it."
                ),
            ),
            CheckpointEstimate(
                id="gpu-mtbf", symbol="gpu_mtbf_h",
                name="Time between failures of one GPU",
                value=GPU_MTBF_HOURS, unit="h",
                basis=(
                    "Estimate, taken by value from PhysicsAIFactory, where it "
                    "is illustrative. A workload on g GPUs is interrupted g "
                    "times as often."
                ),
            ),
        ],
        habit_minutes=list(HABIT_MINUTES),
        rows=[
            _row("borrowing", SWEEP_GPUS, borrow_mean),
            *(_row("inquota", g, borrow_mean) for g in sizes),
        ],
        borrower_interval_minutes=tau,
        expected_loss_minutes=tau / 2,
        fixed_interval_minutes=SWEEP_HABIT_MINUTES,
        fixed_expected_loss_minutes=SWEEP_HABIT_MINUTES / 2,
        lost_gpu_minutes=sum(j["lost"] for j in last),
        checkpointing_gpu_minutes=_writing(last),
        fixed_lost_gpu_minutes=fixed_lost,
        caveats=[
            (
                f"The day contains {reclaims} reclaim, so its lost work is one "
                "draw. The interval sets the expected loss, which is half an "
                "interval per reclaim."
            ),
            (
                "The waste rates are first-order: time spent writing plus "
                "expected work lost, as shares of the workload's GPU time."
            ),
            (
                "Changing the interval while a workload runs assumes the "
                "training code allows it. Some training stacks fix the "
                "interval at launch."
            ),
        ],
    )


# --- the prose ---------------------------------------------------------------


def _n(value: float) -> str:
    """A count with thousands separators; one decimal only when needed."""
    return f"{value:,.0f}" if float(value).is_integer() else f"{value:,.1f}"


def _young_copy(runs: dict[str, list[dict]], borrow_mean: int) -> list[tuple[str, str, str]]:
    """(phase, label, description) per tick. Steps that say nothing about
    checkpoints keep the default day's words. The five that do are rebuilt
    here from this run's own numbers, so they stay true at any slider
    position; tests/test_checkpoint_day.py checks them against the trace."""
    copy = _copy()
    snaps = runs["reclaim"]
    delta = CHECKPOINT_WRITE_MINUTES

    def job(i: int, job_id: str) -> dict:
        return next(j for j in snaps[i]["jobs"] if j["id"] == job_id)

    # 10:00, the sweep starts over quota.
    sweep3, train3 = job(3, SWEEP_ID), job(3, TRAIN_ID)
    tau = sweep3["interval"]
    tau_exact = optimal_interval(delta, borrow_mean)
    whose = "Daly's" if approximation_for(delta, borrow_mean) == "daly" else "Young's"
    hw_hours = train3["mean"] / 60
    hw_tau_hours = optimal_interval(delta, train3["mean"]) / 60
    # 14:10 and 14:11, the reclaim.
    sweep5, sweep6 = job(5, SWEEP_ID), job(6, SWEEP_ID)
    held = snaps[5]["now"] - sweep5["started"]
    progress, saved = sweep5["progress"], sweep5["saved"]
    unsaved = progress - saved
    lost = sweep6["lost"]
    gpus = sweep5["gpus"]
    sweep_writing = sweep5["write_minutes"] * gpus
    waste = waste_rate(tau, delta, borrow_mean)
    _, _, fixed_lost = _fixed_day()
    # 18:00, the sweep resumes inside quota.
    sweep7 = job(7, SWEEP_ID)
    left = sweep7["interval"]
    waited = sweep7["waited"]
    # 20:00, the ledger.
    end = snaps[8]
    explore = job(8, EXPLORE_ID)
    useful = sum(j["gpus"] * j["progress"] for j in end["jobs"])
    writing = _writing(end["jobs"])
    allocated = end["ledger"]["allocated"]
    stopping = end["ledger"]["terminating"]
    hourly = waste_rate(max(HABIT_MINUTES), delta, train3["mean"])
    if explore["status"] == "done":
        explore_now = "The Robotics exploration run has finished."
        explore_plain = "The small Robotics job has finished."
    else:
        explore_now = (
            f"In the default day the Robotics exploration run finishes now. "
            f"Here it has borrowed its 2 GPUs all day, completed "
            f"{explore['writes']} checkpoint writes, and has "
            f"{explore['work'] - explore['progress']} minutes of work left."
        )
        explore_plain = (
            f"The small Robotics job borrowed its GPUs all day, so it kept "
            f"stopping to save. It saved {explore['writes']} times and still "
            f"has {explore['work'] - explore['progress']} minutes of work to do."
        )

    copy[3] = (
        "borrow", copy[3][1],
        L(
            novice=(
                f"At ten Vision starts a sweep on 8 more GPUs than its share "
                f"allows. Nobody is using them, so it may borrow them, and "
                f"borrowed GPUs can be taken back at any moment. A job "
                f"protects itself by saving its progress, and in this "
                f"version of the day saving is not free: each save stops the "
                f"work for {delta} minutes. Save too often and the job "
                f"spends its time saving. Save too seldom and it loses a "
                f"lot when it is stopped. The best gap depends on how often "
                f"the job expects to be stopped. For a borrower we guess "
                f"once every {_n(borrow_mean)} minutes, and that gives a "
                f"save every {tau} minutes of work. Vision's other training "
                f"job is inside the team's share, so only a broken GPU can "
                f"stop it, and we guess that happens about once in "
                f"{_n(hw_hours)} hours. Its best gap comes out longer than "
                f"the whole job, so it does not save until it has finished. "
                f"These are guesses, not measurements."
            ),
            standard=(
                f"At 10:00 Vision submits a hyperparameter sweep of 8 GPUs. "
                f"Vision is at 12 of 12, so the request is over quota; the "
                f"sweep is preemptible and 14 GPUs are idle, so it is bound "
                f"to 8 of them. gpusBorrowed is 8 and gpusIdle 6. In this "
                f"run a checkpoint write takes {delta} minutes of the "
                f"workload's own time, and each training workload sets its "
                f"interval from how often it expects to be interrupted. A "
                f"borrower can be reclaimed at any moment. Its mean time to "
                f"a reclaim is taken as {_n(borrow_mean)} minutes, so "
                f"{whose} interval for a {delta}-minute write is "
                f"{tau_exact:.1f} minutes, and the sweep checkpoints after "
                f"every {tau} minutes of work. The distributed training job "
                f"beside it is inside quota. Only hardware interrupts it, "
                f"about once in {_n(hw_hours)} hours for its 8 GPUs, and the "
                f"same formula gives {hw_tau_hours:.1f} hours, which is "
                f"longer than the job. It writes nothing until it finishes. "
                f"The write time, the reclaim interval and the GPU failure "
                f"interval are estimates."
            ),
            expert=(
                f"10:00: sweep borrows 8. Interval {tau} min (write {delta} "
                f"min, M_b {_n(borrow_mean)} min, estimates). In-quota "
                f"training writes nothing before it finishes."
            ),
        ),
    )
    copy[5] = (
        "return", copy[5][1],
        L(
            novice=(
                f"At ten past two the NLP team asks for 8 GPUs. That is "
                f"inside its share, but every GPU is busy, so Run:ai takes "
                f"back borrowed ones. It picks Vision's sweep, which holds 8 "
                f"of them, and tells it to stop. The sweep has had its GPUs "
                f"for {held} minutes. It spent {sweep5['write_minutes']} of "
                f"those minutes saving, so it has done {progress} minutes of "
                f"real work, and the last save it finished covers the first "
                f"{saved}. The 2 GPUs Robotics borrowed are left alone, "
                f"because 8 is all NLP asked for."
            ),
            standard=(
                f"At 14:10 NLP submits a fine-tuning job of 8 GPUs. NLP is "
                f"at 2 of 12, so the request is in quota, and gpusIdle is 0. "
                f"The scheduler reclaims from the project furthest over "
                f"quota: Vision's sweep, 8 over-quota GPUs, preemptible, is "
                f"told to stop and gpusTerminating is 8. The sweep has held "
                f"its GPUs for {held} minutes. Checkpoint writes took "
                f"{sweep5['write_minutes']} of them ({sweep5['writes']} "
                f"completed), so its progress is {progress} minutes of work "
                f"and its last completed checkpoint is at {saved}. Robotics' "
                f"2 borrowed GPUs are not touched. guaranteesViolated is 0 "
                f"because the GPUs NLP is owed are already on their way."
            ),
            expert=(
                f"14:10: reclaim picks v-sweep. Held {held} min, progress "
                f"{progress}, checkpointed {saved}, {sweep5['writes']} writes."
            ),
        ),
    )
    copy[6] = (
        "reclaim", copy[6][1],
        L(
            novice=(
                f"One minute later the sweep is off its 8 GPUs and NLP's "
                f"job is running on them. The sweep keeps the {saved} "
                f"minutes it had saved and loses the {unsaved} minutes it "
                f"did after that: {unsaved} minutes on {gpus} GPUs is "
                f"{_n(lost)} GPU-minutes. In the usual version of this day, "
                f"with a save every {SWEEP_HABIT_MINUTES} minutes, the same "
                f"stop loses {_n(fixed_lost)}. Do not read too much into "
                f"that one comparison. The stop happened to come {unsaved} "
                f"minutes after a save, and it could have come at any "
                f"point. What the gap between saves really sets is the "
                f"average loss, which is half a gap: {_n(tau / 2)} minutes "
                f"with a save every {tau}, against "
                f"{_n(SWEEP_HABIT_MINUTES / 2)} with a save every "
                f"{SWEEP_HABIT_MINUTES}. The saving has a price too. The "
                f"sweep has spent {_n(sweep_writing)} GPU-minutes writing "
                f"its saves."
            ),
            standard=(
                f"At 14:11 the sweep is evicted to pending and NLP's job is "
                f"bound to the 8 GPUs it freed, after a one-minute wait. "
                f"The sweep keeps the {saved} minutes its last checkpoint "
                f"holds and loses the {unsaved} after it: lostGpuMinutes is "
                f"{unsaved} x {gpus} = {_n(lost)}. Its writes have cost "
                f"{_n(sweep_writing)} GPU-minutes so far. The default day, "
                f"with a fixed {SWEEP_HABIT_MINUTES}-minute interval and "
                f"free writes, loses {_n(fixed_lost)} at the same reclaim. "
                f"That comparison is one draw: this reclaim landed "
                f"{unsaved} minutes after a write. What the interval sets "
                f"is the expected loss, half an interval per reclaim: "
                f"{_n(tau / 2)} minutes at {tau}, against "
                f"{_n(SWEEP_HABIT_MINUTES / 2)} at {SWEEP_HABIT_MINUTES}. "
                f"To first order the sweep's waste while it borrows is "
                f"{waste:.1%} of its GPU time, writing and expected loss "
                f"together, on an estimated {_n(borrow_mean)} minutes "
                f"between reclaims."
            ),
            expert=(
                f"14:11: lost {unsaved} x {gpus} = {_n(lost)} GPU-min (one "
                f"draw; expected {_n(tau / 2)} min x {gpus}). Writes so far "
                f"{_n(sweep_writing)} GPU-min."
            ),
        ),
    )
    copy[7] = (
        "resume", copy[7][1],
        L(
            novice=(
                f"At six in the evening Vision's first training job "
                f"finishes and frees 8 GPUs. It ran inside Vision's share "
                f"all day and never stopped to save. The sweep, which "
                f"waited {waited} minutes, starts again from the {saved} "
                f"minutes it had saved. This time it is inside Vision's "
                f"share, so nobody can take its GPUs back. Only a broken "
                f"GPU can stop it now, and we guess that is rare. So the "
                f"sweep changes its habit on the spot. It has {left} "
                f"minutes of work left, and its best gap between saves is "
                f"now longer than that, so it will not save again until it "
                f"has finished. Not every training program can change its "
                f"saving habit while it runs. Some fix it when the job "
                f"starts."
            ),
            standard=(
                f"At 18:00 Vision's distributed training job completes and "
                f"frees 8 GPUs. It ran inside quota all day and wrote no "
                f"checkpoint. The sweep, pending for {waited} minutes, is "
                f"bound in the in-quota pass (4 + 8 = 12) and resumes from "
                f"minute {saved}. Its quota status has changed, so its "
                f"interval is worked out again. Inside quota only hardware "
                f"interrupts it, about once in {_n(hw_hours)} hours for 8 "
                f"GPUs on the estimate of {_n(GPU_MTBF_HOURS)} hours per "
                f"GPU, which gives an interval of {hw_tau_hours:.1f} hours. "
                f"The sweep has {left} minutes of work left, so the "
                f"interval is capped there and it writes nothing more "
                f"before it finishes. Changing the interval in a running "
                f"workload assumes the training code allows it; some stacks "
                f"fix it at launch."
            ),
            expert=(
                f"18:00: sweep resumes in quota from minute {saved}. "
                f"Interval {hw_tau_hours:.1f} h, capped at the {left} min left."
            ),
        ),
    )
    copy[8] = (
        "steady", copy[8][1],
        L(
            novice=(
                f"At eight in the evening the day can be added up. "
                f"{explore_plain} The GPUs were in use for "
                f"{_n(allocated)} GPU-minutes. Of those, {_n(useful)} were "
                f"work that was kept, {_n(lost)} were work thrown away when "
                f"the sweep was stopped, {_n(stopping)} went by while it was "
                f"stopping, and {_n(writing)} were spent saving. Those four "
                f"add up exactly. In the usual version of the day the sweep "
                f"lost {_n(fixed_lost)} GPU-minutes, but that version "
                f"pretends saving costs nothing. The lesson is the habit "
                f"and not this one total: a job on borrowed GPUs should "
                f"save about every {tau} minutes, and the same job inside "
                f"its own share need hardly save at all. The time a save "
                f"takes, how often borrowers are stopped, and how often a "
                f"GPU breaks are all guesses here, and the day has only one "
                f"stop in it."
            ),
            standard=(
                f"At 20:00 the ledger is read. {explore_now} gpusAllocated "
                f"is {sum(j['gpus'] for j in end['jobs'] if j['status'] == 'running')} "
                f"and nothing is pending. The ledger closes with a fourth "
                f"term: allocated {_n(allocated)} GPU-minutes = useful "
                f"{_n(useful)} + lost {_n(lost)} + {_n(stopping)} held "
                f"during the eviction + {_n(writing)} writing checkpoints. "
                f"Against the default day, which charges nothing for a "
                f"write, lost work goes from {_n(fixed_lost)} to "
                f"{_n(lost)} GPU-minutes on this one reclaim. The larger "
                f"difference is inside quota: the training workloads there "
                f"wrote nothing all day, where an hourly checkpoint at "
                f"{delta} minutes a write would take {hourly:.1%} of their "
                f"GPU time. The write time, the {_n(borrow_mean)} minutes "
                f"between reclaims and the {_n(GPU_MTBF_HOURS)} hours "
                f"between GPU failures are estimates, and the day contains "
                f"one reclaim."
            ),
            expert=(
                f"20:00: {_n(allocated)} = {_n(useful)} useful + {_n(lost)} "
                f"lost + {_n(stopping)} terminating + {_n(writing)} "
                f"checkpointing. Inputs are estimates; one reclaim."
            ),
        ),
    )
    return copy
