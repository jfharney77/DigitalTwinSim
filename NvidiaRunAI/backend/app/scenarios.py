"""Failure scenario: a workload that cannot be interrupted asks to borrow.

The spec for this scenario imagined a borrower that cannot be evicted, with
the quota's owner left waiting. NVIDIA's documentation rules that out: a
non-preemptible workload may run only inside its project's deserved quota.
So the scenario plays what the rule does instead. It is the same day as
``engine.simulate()`` with one change: Vision submits its hyperparameter
sweep at priority 125 (high), which makes it non-preemptible.

The sweep is over Vision's quota, so it may not borrow. It waits from 10:00
to 18:00 while GPUs it would fit on stand idle, which is the one thing the
happy path's hero counter says never happens. In exchange nothing is ever
evicted: NLP's request at 14:10 starts at once on idle GPUs, and no work is
lost. The twin's catalog already states this consequence and says the trace
does not show it. This trace does.

Every number comes from the same scheduler as the happy path
(``engine.run`` and ``engine.build_trace``); this module authors only the
one priority, the ticks and the prose.

What is sourced and what is not:

* priority 100 and above is non-preemptible; a non-preemptible workload is
  never preempted and may be scheduled only within deserved quota; only
  preemptible workloads may use over-quota resources (NVIDIA Run:ai docs,
  Concepts and Principles, How the Scheduler Works);
* "high" is priority 125 (Workload Priority and Preemption);
* that a submitter would give a sweep that priority, the pool, the
  workloads and every time of day are illustrative;
* version 3.0 adds a semi-preemptible mode that splits one workload between
  the two kinds. It is named in the catalog and not modelled here.

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import NON_PREEMPTIBLE_FROM, POLICIES, POOL_INFO, build_trace, run
from .leveling import L
from .models import FailureScheduleState, PoolInfo, ScenarioInfo, SourceLink

DEFAULT_SCENARIO_ID = "one-day"
SCENARIO_ID = "non-preemptible-over-quota"

#: The one change to the day: the sweep is submitted at priority "high".
SWEEP = "v-sweep"
SWEEP_PRIORITY = 125
PRIORITIES = {SWEEP: SWEEP_PRIORITY}

#: The happy path's ticks without 07:00 (nothing happens) and without 14:11
#: (there is no eviction to wait a minute for).
TICKS = (60, 120, 180, 240, 430, 660, 780)

PHASE_ORDER = ["inquota", "waits", "unhurt", "admitted", "steady"]

#: UI dwell per step: longest where GPUs stand idle beside a waiting job.
COSTS = [1, 1, 4, 3, 2, 1, 1]


def _source(fragment: str) -> SourceLink:
    """One of the map's own sources, by a piece of its URL, so the scenario
    cites nothing the twin has not already read."""
    return next(s for s in ANATOMY.sources if fragment in s.url)


HAPPY = ScenarioInfo(
    id=DEFAULT_SCENARIO_ID,
    name="One day on the pool",
    summary=(
        "Three teams share 32 GPUs. Idle quota is lent to interruptible "
        "work and taken back within a minute when its owner asks."
    ),
    hero_metric="idle GPUs a waiting job would fit on",
    holds="No GPU sits idle while a job that fits waits, and no guarantee is broken.",
    basis=(
        "The scheduling rules are NVIDIA's documentation. The pool, the "
        "workloads and the times are illustrative."
    ),
    sources=[_source("scheduling/how-the-scheduler-works")],
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="A job that cannot be interrupted asks to borrow",
    summary=(
        "Vision submits its sweep as non-preemptible. It is over quota, so "
        "it may not borrow. It waits eight hours beside idle GPUs, and "
        "nobody is ever evicted."
    ),
    hero_metric="idle GPUs a waiting job would fit on",
    holds=(
        "No GPU is given to two workloads, no project waits inside its own "
        "quota, and nothing is evicted. The sweep's wait is counted in "
        "minutes and the idle GPUs beside it are counted on every step."
    ),
    basis=(
        "Documented by NVIDIA: a priority of 100 or more is "
        "non-preemptible, and a non-preemptible workload runs only inside "
        "deserved quota. So Run:ai never lets an uninterruptible workload "
        "borrow, which is the case this scenario was first written for. "
        "This twin's reading: that a team would submit a sweep this way. "
        "The pool, the workloads and the times are illustrative."
    ),
    sources=[
        _source("scheduling/concepts-and-principles"),
        _source("scheduling/workload-priority-control"),
        _source("scheduling/how-the-scheduler-works"),
    ],
)

SCENARIOS = [HAPPY, SCENARIO]

#: The setup as served beside the failure trace: the same pool, with the
#: sweep's priority and preemptibility as this scenario submits it.
SCENARIO_POOL: PoolInfo = POOL_INFO.model_copy(
    update={
        "jobs": [
            j.model_copy(
                update={
                    "priority": SWEEP_PRIORITY,
                    "preemptible": SWEEP_PRIORITY < NON_PREEMPTIBLE_FROM,
                }
            )
            if j.id == SWEEP
            else j
            for j in POOL_INFO.jobs
        ]
    }
)


def _copy() -> list[tuple[str, str, str]]:
    """(phase, label, description) per tick. The numbers quoted here are
    checked against the trace in tests/test_scenarios.py."""
    return [
        (
            "inquota", "08:00: three workloads start inside quota",
            L(
                novice=(
                    "This is the same day as the main story with one "
                    "thing changed, and the change comes later. Three "
                    "teams share 32 graphics processors, called GPUs. "
                    "Each team has a quota, a number of GPUs it is "
                    "promised: Vision 12, NLP 12 and Robotics 8. At "
                    "eight in the morning each team starts one job, and "
                    "each job is small enough to fit inside its own "
                    "team's promise, so all three start at once. Ten "
                    "GPUs are busy and 22 are idle. Nobody is waiting "
                    "for anything."
                ),
                standard=(
                    "The same pool and the same day as the main trace: "
                    "32 GPUs, Vision 12, NLP 12, Robotics 8. At 08:00 "
                    "Vision starts an inference service on 4 GPUs, NLP "
                    "notebooks on 2 and Robotics a training job on 4. "
                    "Each request is inside its project's deserved "
                    "quota and is bound in one cycle. gpusAllocated is "
                    "10 and gpusIdle 22. No workload is pending, so "
                    "gpusIdleWhileJobsWait is 0. Nothing differs from "
                    "the main trace yet."
                ),
                expert="08:00. Three in-quota starts. 10 allocated, 22 idle, 0 pending.",
            ),
        ),
        (
            "inquota", "09:00: Vision fills its quota with an 8-GPU gang",
            L(
                novice=(
                    "At nine, Vision starts a big training job that "
                    "needs 8 GPUs at once. Vision already uses 4, and 4 "
                    "plus 8 is 12, exactly its promise, so the job "
                    "starts. Vision is now using everything it was "
                    "promised. Eighteen GPUs are busy and 14 are idle. "
                    "The idle ones belong to the promises of NLP and "
                    "Robotics, who are not using them yet. Remember "
                    "that Vision is full. The next thing Vision asks "
                    "for will be more than its share."
                ),
                standard=(
                    "At 09:00 Vision submits a distributed training "
                    "gang of 8 GPUs. It fits Vision's quota (4 + 8 = "
                    "12) and starts. Vision is at 12 of 12. "
                    "gpusAllocated is 18 and gpusIdle 14: NLP's unused "
                    "10 and Robotics' unused 4. Anything further from "
                    "Vision is over quota, and the rules for over-quota "
                    "requests are what the next step turns on."
                ),
                expert="09:00. Vision at 12 of 12. 18 allocated, 14 idle.",
            ),
        ),
        (
            "waits", "10:00: the sweep may not borrow, and 8 idle GPUs stand beside it",
            L(
                novice=(
                    "At ten, Vision submits another job, a sweep that "
                    "needs 8 GPUs. Here is the one change from the main "
                    "story. The team marks the sweep as high priority, "
                    "so that the scheduler will never interrupt it. "
                    "That sounds safer. But Vision has no promise left, "
                    "so the sweep can only run on GPUs promised to "
                    "other teams. Run:ai has a firm rule about that: "
                    "only a job that can be interrupted may borrow. A "
                    "job that cannot be stopped could never be made to "
                    "give the GPUs back. So the sweep is refused and "
                    "waits. Fourteen GPUs are idle, 8 of them would fit "
                    "it exactly, and it is not allowed to touch them. "
                    "The counter at the top of this page, which stays "
                    "at 0 all through the main story, reads 8. In the "
                    "main story the same sweep, left interruptible, "
                    "started at this moment."
                ),
                standard=(
                    "At 10:00 Vision submits its hyperparameter sweep, "
                    "8 GPUs, and this is the one change from the main "
                    "trace: it is submitted at priority 125 (high). "
                    "NVIDIA's documentation treats a priority of 100 or "
                    "more as non-preemptible, and gives that two "
                    "consequences. The workload is never preempted once "
                    "it runs, and it may be scheduled only within the "
                    "project's deserved quota. Vision is at 12 of 12, "
                    "so the sweep is over quota and may not borrow. It "
                    "stays pending. gpusIdle is 14 and the sweep would "
                    "fit on 8 of them, so gpusIdleWhileJobsWait is 8, "
                    "the value the main trace never shows. This is the "
                    "rule working, not a fault in the scheduler: a "
                    "workload that cannot be evicted could never be "
                    "reclaimed from. guaranteesViolated is still 0, "
                    "because the sweep is not inside anybody's quota."
                ),
                expert="10:00. Sweep at priority 125 is non-preemptible and over quota: pending. 8 idle GPUs it would fit on.",
            ),
        ),
        (
            "waits", "11:00: an interruptible job borrows 2 while the sweep still waits",
            L(
                novice=(
                    "At eleven, Robotics starts two more jobs. The "
                    "first fits its promise. The second does not, but "
                    "it is an ordinary training job that can be "
                    "interrupted, so it is allowed to borrow 2 idle "
                    "GPUs. Put the two side by side. A small job that "
                    "agrees to be stopped if needed is running on "
                    "borrowed GPUs. The sweep, which refused that "
                    "bargain, has been waiting an hour, and 8 GPUs it "
                    "could use are still idle. Asking never to be "
                    "interrupted did not make the sweep safer. It made "
                    "it wait."
                ),
                standard=(
                    "At 11:00 Robotics submits a policy-training job of "
                    "4 GPUs, which completes its quota of 8, and an "
                    "exploration run of 2 GPUs, which is over quota. "
                    "The exploration run is preemptible, so it borrows "
                    "2 idle GPUs. gpusAllocated is 24, gpusIdle 8, "
                    "gpusBorrowed 2. The sweep has now waited 60 "
                    "minutes and is still pending, and the 8 idle GPUs "
                    "are exactly its size: gpusIdleWhileJobsWait is "
                    "still 8. The two over-quota requests differ only "
                    "in preemptibility. The one that can be evicted "
                    "runs, and the one that cannot waits."
                ),
                expert="11:00. Preemptible run borrows 2. Sweep pending 60 min; 8 idle GPUs it would fit on.",
            ),
        ),
        (
            "unhurt", "14:10: NLP asks for its quota and gets it with no eviction",
            L(
                novice=(
                    "At ten past two, NLP asks for 8 GPUs for a job of "
                    "its own. NLP is inside its promise, so it must get "
                    "them. In the main story this was the hard moment: "
                    "the sweep was running on those GPUs, it was told "
                    "to stop, and 200 GPU-minutes of its work were "
                    "thrown away. Here there is nothing to take back. "
                    "The 8 GPUs are idle, and NLP's job starts on them "
                    "at once. Nobody is stopped and no work is lost. "
                    "All 32 GPUs are busy now, so the sweep is no "
                    "longer waiting beside idle GPUs. It is simply "
                    "waiting. It has waited 250 minutes, and those 8 "
                    "GPUs were idle for every one of them."
                ),
                standard=(
                    "At 14:10 NLP submits a fine-tuning job of 8 GPUs, "
                    "inside its quota (2 + 8 = 10 of 12). The 8 GPUs it "
                    "is entitled to are idle, so it is bound in the "
                    "same cycle. ownerWaitMinutes is 0, evictions 0, "
                    "lostGpuMinutes 0. In the main trace this is the "
                    "reclaim: the sweep is evicted, 200 GPU-minutes are "
                    "lost, and NLP waits one minute. Here the price was "
                    "paid another way. The pool is full, 32 of 32, so "
                    "gpusIdleWhileJobsWait returns to 0, and the sweep "
                    "has waited 250 minutes. For all of them 8 idle "
                    "GPUs would have held it: 2,000 GPU-minutes idle "
                    "beside a waiting job."
                ),
                expert="14:10. NLP starts in quota at once: 0 wait, 0 evictions, 0 lost. Sweep pending 250 min.",
            ),
        ),
        (
            "admitted", "18:00: the sweep starts inside quota after 480 minutes",
            L(
                novice=(
                    "At six in the evening Vision's big training job "
                    "finishes and hands back 8 GPUs. Now the sweep fits "
                    "inside Vision's own promise, so it finally starts. "
                    "It has waited eight hours, 480 minutes, and it "
                    "starts from nothing. In the main story the sweep "
                    "had already done hours of work by this time, lost "
                    "a little of it when it was interrupted, and was "
                    "picking up again from minute 225. The job that "
                    "could be interrupted is far ahead of the job that "
                    "could not."
                ),
                standard=(
                    "At 18:00 Vision's training gang completes and "
                    "frees 8 GPUs. Vision is at 4 of 12, so the sweep "
                    "now fits inside deserved quota and is bound: a "
                    "non-preemptible workload, in quota, as the rule "
                    "requires. It waited 480 minutes and starts at "
                    "minute 0. In the main trace the preemptible sweep "
                    "resumes at this tick from its checkpoint at minute "
                    "225, having lost 200 GPU-minutes to one eviction. "
                    "gpusAllocated is 32 and nothing is pending."
                ),
                expert="18:00. Sweep admitted in quota after 480 min pending, from minute 0.",
            ),
        ),
        (
            "steady", "20:00: the day's ledger, 18,520 useful GPU-minutes",
            L(
                novice=(
                    "By eight in the evening the day can be added up. "
                    "With the sweep marked never to be interrupted, the "
                    "pool did 18,520 GPU-minutes of useful work. In the "
                    "main story it did 20,312. The sweep itself has 120 "
                    "minutes of progress where it had 345. Nothing was "
                    "ever evicted and no team waited for its own "
                    "promise, so the rule did protect everyone else. "
                    "The cost fell on the job that asked for the "
                    "protection, and on 8 GPUs that sat idle for more "
                    "than four hours while it waited. Run:ai did "
                    "exactly what its documentation says. The lesson is "
                    "about what to ask for."
                ),
                standard=(
                    "At 20:00 the ledger reads 18,520 useful "
                    "GPU-minutes, against 20,312 in the main trace and "
                    "17,440 under a static partition. The sweep stands "
                    "at 120 minutes of progress against 345 in the main "
                    "trace. evictions, lostGpuMinutes, "
                    "ownerWaitMinutes and guaranteesViolated are all 0 "
                    "for the whole day, and no GPU was ever bound to "
                    "two workloads. The GPU-minute ledger closes as "
                    "before: allocated + idle = 32 x elapsed. So the "
                    "non-preemptible request bought certainty for "
                    "everyone but itself, and the cost is the counter "
                    "this twin exists to keep at 0: 8 GPUs idle beside "
                    "a waiting job from 10:00 to 14:10."
                ),
                expert="20:00. 18,520 useful GPU-min (main trace 20,312; static 17,440). 0 evictions, 0 lost.",
            ),
        ),
    ]


def simulate_non_preemptible() -> list[FailureScheduleState]:
    """The day with the sweep submitted non-preemptible, as pure data."""
    runs = {
        policy: run(policy, priorities=PRIORITIES, ticks=TICKS) for policy in POLICIES
    }
    return build_trace(runs, _copy(), state_cls=FailureScheduleState, costs=COSTS)
