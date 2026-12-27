"""Graded labs for the Run:ai twin (``docs/LAB_PATTERN.md``,
``future_enhancements/27``).

The trace page plays one fixed day. A lab states a goal and leaves the
policy, the quotas and one checkpoint interval to the reader: the engine's
own scheduler runs them and ``grade_scenario`` scores the day.

Pure module, same rule as ``engine.py``: no FastAPI, no IO, no clock, no
randomness (AST-checked in ``tests/test_labs.py``).

* ``measure()`` turns one run into named numbers. The work rate is useful
  GPU-minutes divided by the minutes in the day, so an empty pool, a day
  with workloads left out and a day that strands or throws away work all
  deliver less. It is an illustrative proxy, not a benchmark.
* ``LABS``: three labs of rising difficulty. Every criterion cites an entry
  of ``presets.EXPLAINS`` and carries its equation verbatim.
* ``REFERENCE_SOLUTIONS`` / ``GAMING_ATTEMPTS`` stay server-side.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from .engine import scenario_summary, simulate_scenario
from .leveling import L
from .models import RunState, RunSummary, Scenario
from .presets import EXPLAINS

_EQ = {e.id: e.equation for e in EXPLAINS}


# --- measurement -------------------------------------------------------------

def measure(
    scenario: Scenario, trace: list[RunState], summary: RunSummary
) -> dict[str, float]:
    """One run as named numbers. Keys are the wire names criteria refer to.
    Everything is read from the trace's steps; the summary carries the same
    tables' end-of-day totals."""
    last = trace[-1]

    def waited(project: str) -> float:
        return float(sum(j.waited_minutes for j in last.jobs if j.project == project))

    return {
        "workGpus": round(last.useful_gpu_minutes / last.elapsed_minutes, 2),
        "usefulGpuHours": round(last.useful_gpu_minutes / 60, 1),
        "idleGpuHours": round(last.idle_gpu_minutes / 60, 1),
        "lostGpuMinutes": float(last.lost_gpu_minutes),
        "evictions": float(last.evictions),
        "ownerWaitMinutes": float(last.owner_wait_minutes),
        "workloadsSubmitted": float(sum(j.status != "unsubmitted" for j in last.jobs)),
        "peakIdleWhileJobsWait": float(max(s.gpus_idle_while_jobs_wait for s in trace)),
        "peakGuaranteesViolated": float(max(s.guarantees_violated for s in trace)),
        "visionWaitMinutes": waited("vision"),
        "nlpWaitMinutes": waited("nlp"),
        "roboticsWaitMinutes": waited("robotics"),
        "borrowingAllowed": 0.0 if scenario.policy == "static" else 1.0,
        "visionQuota": float(summary.vision_quota),
        "nlpQuota": float(summary.nlp_quota),
        "roboticsQuota": float(summary.robotics_quota),
        "sweepCheckpointMinutes": float(scenario.sweep_checkpoint_minutes),
    }


# --- criteria shared between labs ---------------------------------------------

def _work(floor: float) -> Criterion:
    return Criterion(
        id="work", label="Delivered work: GPUs doing useful work, on average",
        metric="workGpus", op=">=", threshold=floor, unit="GPUs", weight=2.0,
        guards_work=True, explain_id="work-rate", equation=_EQ["work-rate"],
        why=L(
            standard=(
                "The work is the GPU-minutes the day's workloads ran and "
                "kept, divided by the minutes in the day. Leaving "
                "workloads out, stranding them behind a fence or losing "
                "their progress to an eviction lowers it, so an empty "
                "pool cannot pass this line."
            ),
            novice=(
                "This line checks that the pool actually did its job. It "
                "adds up the minutes that jobs ran and kept their "
                "results, and divides by the length of the day. If jobs "
                "are left out, or kept waiting beside free processors, "
                "or lose their progress when stopped, the figure drops. "
                "A pool with nothing running meets every other target "
                "easily, and this line is what stops that from counting "
                "as a pass."
            ),
            expert="Kept GPU-minutes ÷ elapsed ≥ floor. An empty or stranded pool fails here.",
        ),
    )


def _all_submitted() -> Criterion:
    return Criterion(
        id="all-submitted", label="All eight workloads are submitted",
        metric="workloadsSubmitted", op=">=", threshold=8, unit="workloads",
        explain_id="quota-ledger", equation=_EQ["quota-ledger"],
        why=L(
            standard=(
                "The day's demand is larger than the pool, and that is "
                "the problem the lab sets. Withdrawing a workload makes "
                "room by removing work, so the count of workloads "
                "submitted is measured."
            ),
            novice=(
                "The teams ask for more processors than the pool has, "
                "and working out who gets them is the whole exercise. "
                "Taking a job out of the day would make room by doing "
                "less work, which is not a solution. So the grader "
                "counts how many jobs were sent in."
            ),
            expert="Demand exceeds the pool by design. Workloads submitted are counted.",
        ),
    )


def _no_stranded_gpus() -> Criterion:
    return Criterion(
        id="no-stranded-gpus", label="No GPU idle while a job that fits waits",
        metric="peakIdleWhileJobsWait", op="<=", threshold=0, unit="GPUs",
        explain_id="fence", equation=_EQ["fence"],
        why=L(
            standard=(
                "This is the largest value the first hero counter "
                "reached on any step. A fence leaves over-quota "
                "workloads pending beside idle GPUs. A policy that lets "
                "preemptible work borrow keeps it at 0."
            ),
            novice=(
                "This line looks at every step of the day and takes the "
                "worst moment: how many processors were standing free "
                "while a job that could have used them waited. If "
                "shares are fences, that happens. If jobs that can be "
                "stopped are allowed to borrow, it does not."
            ),
            expert="Peak of gpusIdleWhileJobsWait over the trace. Non-zero under a static partition.",
        ),
    )


def _nlp_served(minutes: float) -> Criterion:
    return Criterion(
        id="nlp-served", label="NLP's workloads wait",
        metric="nlpWaitMinutes", op="<=", threshold=minutes, unit="min", weight=2.0,
        explain_id="owner-wait", equation=_EQ["owner-wait"],
        why=L(
            standard=(
                "NLP's fine-tuning arrives in the afternoon to a full "
                "pool. If it fits inside NLP's quota and the policy "
                "reclaims, it waits for one eviction. If NLP's quota is "
                "too small for it, or nothing is ever reclaimed, it "
                "waits for another workload to finish."
            ),
            novice=(
                "The language team sends in a big job in the afternoon, "
                "when every processor is busy. If the job fits inside "
                "the team's share and the scheduler is allowed to take "
                "processors back, the job waits about a minute. If the "
                "team's share is too small for the job, or nothing is "
                "ever taken back, it waits for hours until some other "
                "job finishes."
            ),
            expert="Entitled + reclaim: one eviction. Under-quota'd or no reclaim: waits for a completion.",
        ),
    )


def _little_lost(minutes: float) -> Criterion:
    return Criterion(
        id="little-lost", label="Work lost to evictions",
        metric="lostGpuMinutes", op="<=", threshold=minutes, unit="GPU-min",
        weight=2.0, explain_id="lost-work", equation=_EQ["lost-work"],
        why=L(
            standard=(
                "An evicted workload loses the minutes it ran since its "
                "last checkpoint, times its GPUs. The eviction happens "
                "when the owner asks, so the loss depends on where that "
                "moment falls in the checkpoint interval."
            ),
            novice=(
                "A job that is stopped keeps its last saved progress "
                "and loses everything after it. The loss is the minutes "
                "since that save multiplied by the processors the job "
                "was using. The job is stopped when another team asks "
                "for its share back, so what matters is how long ago "
                "the last save was at that moment."
            ),
            expert="(progress mod interval) × GPUs at the eviction. The interval sets the exposure.",
        ),
    )


# --- lab 1: lose less at the reclaim -----------------------------------------

_DAY = Scenario()

LOSE_LESS = Lab(
    id="lose-less-at-the-reclaim",
    title="Lose less at the reclaim",
    difficulty=1,
    goal=LabGoal(
        statement=L(
            standard=(
                "The lab starts with the trace's own day. Vision's sweep "
                "borrows idle quota and is evicted when NLP asks for its "
                "GPUs back, losing the work since its last checkpoint. "
                "Keep the lending and the reclaim, and make the eviction "
                "cost less."
            ),
            novice=(
                "The starting day is the one the main page plays. The "
                "vision team's sweep borrows processors that nobody was "
                "using. In the afternoon the language team wants them "
                "back, the sweep is stopped, and it loses the work it "
                "had not saved. Keep the borrowing and the handing back "
                "as they are, and make the sweep lose less when it is "
                "stopped."
            ),
            expert="Default day: the borrower loses work at the reclaim. Keep lend-and-reclaim; cut the loss.",
        ),
        constraints=[
            L(
                standard="All eight workloads are submitted, and no GPU is idle while a job that fits waits.",
                novice=(
                    "Every one of the eight jobs must be sent in, and no "
                    "processor may stand free while a job that could use "
                    "it is waiting."
                ),
                expert="8 workloads; peak idle-while-waiting = 0.",
            ),
            L(
                standard="NLP's workloads wait 5 minutes or less in total.",
                novice=(
                    "The language team's jobs may wait no more than 5 "
                    "minutes altogether, so the team still gets its "
                    "share promptly."
                ),
                expert="NLP wait ≤ 5 min.",
            ),
            L(
                standard="Evictions throw away 80 GPU-minutes of work or less.",
                novice=(
                    "No more than 80 processor-minutes of work may be "
                    "lost when jobs are stopped."
                ),
                expert="Lost ≤ 80 GPU-min.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work must reach 25.5 GPUs doing useful work "
                "on average over the day."
            ),
            novice=(
                "The pool still has to do its job. On average over the "
                "day, at least 25.5 processors must be doing work that "
                "is kept."
            ),
            expert="Work ≥ 25.5 GPUs (useful GPU-minutes ÷ minutes in the day).",
        ),
    ),
    criteria=[
        _work(25.5),
        _all_submitted(),
        _no_stranded_gpus(),
        _nlp_served(5),
        _little_lost(80),
    ],
    objective=Objective(
        label="Work lost to evictions", metric="lostGpuMinutes",
        direction="minimize", par=0, worst=80, unit="GPU-min",
        explain_id="lost-work", equation=_EQ["lost-work"],
    ),
    hints=[
        L(
            standard=(
                "Step to the afternoon request and read the sweep's row "
                "of the workload table: work done, work saved, and the "
                "checkpoint interval."
            ),
            novice=(
                "Play the day to the step where the afternoon request "
                "arrives. Find the sweep in the table of jobs. It shows "
                "how much work the sweep has done, how much of that is "
                "saved, and how often it saves."
            ),
            expert="At the request step, compare the sweep's done and saved minutes.",
        ),
        L(
            standard=(
                "The loss is the minutes since the last checkpoint times "
                "the sweep's GPUs. The eviction time does not move when "
                "you change the interval; the last checkpoint before it "
                "does."
            ),
            novice=(
                "What is lost is the time since the last save, "
                "multiplied by the processors the sweep uses. The "
                "moment the sweep is stopped stays the same whatever "
                "you choose. What changes is how recently it saved "
                "before that moment."
            ),
            expert="Loss = (run minutes mod interval) × GPUs; the eviction instant is fixed.",
        ),
        L(
            standard=(
                "Try intervals and read done against saved at the "
                "request step. An interval that divides the minutes the "
                "sweep has run by then leaves nothing unsaved."
            ),
            novice=(
                "Try different save intervals and look at the same step "
                "each time. If the minutes the sweep has run are an "
                "exact number of intervals, the last save happens right "
                "at that moment and nothing is lost."
            ),
            expert="Pick an interval that divides the sweep's run time at the eviction.",
        ),
    ],
    start=_DAY.model_dump(by_alias=True),
)


# --- lab 2: draw the best fence ----------------------------------------------

_FENCE_START = Scenario(policy="static")

BEST_FENCE = Lab(
    id="draw-the-best-fence",
    title="Draw the best fence",
    difficulty=2,
    goal=LabGoal(
        statement=L(
            standard=(
                "This cluster forbids borrowing: each project may use "
                "its own quota and nothing more. With the quotas the "
                "lab starts with, workloads wait all day beside idle "
                "GPUs. Move the fences so the pool does as much useful "
                "work as a static partition can."
            ),
            novice=(
                "In this exercise no team may ever use more than its "
                "own share. With the starting shares, some jobs wait "
                "all day while processors stand free on the other side "
                "of a fence. Change the shares so the pool gets as much "
                "real work done as it can while the fences stay up."
            ),
            expert="Static partition is fixed. Choose quotas that maximise useful work.",
        ),
        constraints=[
            L(
                standard="The policy stays the static partition: no workload runs over quota.",
                novice=(
                    "The rule stays as it is: shares are fences, and no "
                    "job may borrow."
                ),
                expert="Policy = static.",
            ),
            L(
                standard="All eight workloads are submitted.",
                novice="Every one of the eight jobs must be sent in.",
                expert="8 workloads submitted.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work must reach 23.5 GPUs doing useful work "
                "on average over the day."
            ),
            novice=(
                "On average over the day, at least 23.5 processors must "
                "be doing work that is kept."
            ),
            expert="Work ≥ 23.5 GPUs.",
        ),
    ),
    criteria=[
        _work(23.5),
        _all_submitted(),
        Criterion(
            id="fence-stays", label="The fence stays up: nothing borrows",
            metric="borrowingAllowed", op="<=", threshold=0, unit="",
            explain_id="fence", equation=_EQ["fence"],
            why=L(
                standard=(
                    "The lab is about how good a static partition can "
                    "be. A policy that lends idle quota answers a "
                    "different question, so the policy is measured from "
                    "the run."
                ),
                novice=(
                    "This exercise asks how well fixed shares can work. "
                    "Switching to a rule that lets teams borrow would "
                    "be answering a different question, so the grader "
                    "checks which rule the day was run under."
                ),
                expert="Policy measured: 0 only under the static partition.",
            ),
        ),
    ],
    objective=Objective(
        label="GPUs doing useful work, on average", metric="workGpus",
        direction="maximize", par=25.0, worst=23.5, unit="GPUs",
        explain_id="quota-ledger", equation=_EQ["quota-ledger"],
    ),
    hints=[
        L(
            standard=(
                "Read the pool table for what each project submits over "
                "the day, in GPUs, and compare the totals with the "
                "quotas. Whatever is beyond a quota never runs behind a "
                "fence."
            ),
            novice=(
                "Look at the list of jobs and add up how many "
                "processors each team asks for over the day. Compare "
                "each total with the team's share. Behind a fence, "
                "anything past the share never runs."
            ),
            expert="Sum each project's gangs against its quota; the excess never starts.",
        ),
        L(
            standard=(
                "A workload is a gang: it starts on all of its GPUs or "
                "none. A quota a few GPUs short of a project's next "
                "workload buys nothing, and those GPUs are worth more "
                "to another project."
            ),
            novice=(
                "A job needs all of its processors at once. A share "
                "that is a little too small for a team's next job is "
                "wasted on that team, because the job still cannot "
                "start. Those processors would be more use in another "
                "team's share."
            ),
            expert="Gangs are all-or-nothing: size quotas to whole workloads, not to totals.",
        ),
        L(
            standard=(
                "The three projects ask for more than the pool, so one "
                "of them goes short whatever you draw. Give the quota "
                "to the workloads that run longest, then compare your "
                "best with the policy table's other rows."
            ),
            novice=(
                "The teams together want more than the pool has, so "
                "someone will go short wherever you put the fences. "
                "Give the shares to the jobs that run for the most "
                "hours. When you have your best result, compare it with "
                "the other two rules in the table under the map."
            ),
            expert="Demand exceeds the pool. Cover the longest-running gangs, then read the other policies.",
        ),
    ],
    start=_FENCE_START.model_dump(by_alias=True),
)


# --- lab 3: a guarantee without a fence --------------------------------------

_SQUEEZED = Scenario(vision_quota=20, nlp_quota=4)

GUARANTEE = Lab(
    id="guarantee-without-a-fence",
    title="A guarantee without a fence",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "The lab starts with quotas drawn around the morning's "
                "usage: Vision has most of the pool and NLP almost "
                "none. Nothing is evicted, and NLP's afternoon request "
                "waits for hours because it has no quota to claim. Give "
                "every project a guarantee it can use, and keep the "
                "cost of honouring it small."
            ),
            novice=(
                "The starting shares follow who was busy in the "
                "morning. The vision team has most of the pool and the "
                "language team almost nothing. No job is ever stopped, "
                "but the language team's big afternoon job waits for "
                "hours, because the team has no share to claim. Set "
                "shares that let every team get what it is promised "
                "quickly, and keep down the amount of work lost when "
                "processors are taken back."
            ),
            expert="Start starves NLP's quota. Restore usable guarantees; keep the reclaim cheap.",
        ),
        constraints=[
            L(
                standard=(
                    "All eight workloads are submitted, no GPU is idle "
                    "while a job that fits waits, and no project waits "
                    "inside its quota with nothing being freed for it."
                ),
                novice=(
                    "Every one of the eight jobs must be sent in. No "
                    "processor may stand free while a job that could "
                    "use it waits. And no team may be left waiting for "
                    "its own share with nothing being done about it."
                ),
                expert="8 workloads; both hero counters peak at 0.",
            ),
            L(
                standard=(
                    "NLP's workloads wait 5 minutes or less in total, "
                    "and so do Robotics'."
                ),
                novice=(
                    "The language team's jobs may wait no more than 5 "
                    "minutes altogether, and the same goes for the "
                    "robotics team's jobs."
                ),
                expert="NLP wait ≤ 5 min; Robotics wait ≤ 5 min.",
            ),
            L(
                standard=(
                    "At most one workload is evicted, and evictions "
                    "throw away 80 GPU-minutes of work or less."
                ),
                novice=(
                    "No more than one job may be stopped, and no more "
                    "than 80 processor-minutes of work may be lost."
                ),
                expert="Evictions ≤ 1; lost ≤ 80 GPU-min.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work must reach 25.5 GPUs doing useful work "
                "on average over the day."
            ),
            novice=(
                "The pool still has to do its job. On average over the "
                "day, at least 25.5 processors must be doing work that "
                "is kept."
            ),
            expert="Work ≥ 25.5 GPUs (useful GPU-minutes ÷ minutes in the day).",
        ),
    ),
    criteria=[
        _work(25.5),
        _all_submitted(),
        _no_stranded_gpus(),
        Criterion(
            id="guarantees-kept", label="No project waits inside its quota unanswered",
            metric="peakGuaranteesViolated", op="<=", threshold=0, unit="projects",
            explain_id="entitlement", equation=_EQ["entitlement"],
            why=L(
                standard=(
                    "This is the largest value the second hero counter "
                    "reached. It counts projects with a pending request "
                    "inside their own quota and not enough GPUs idle or "
                    "on their way back. Borrowing without reclaim "
                    "raises it."
                ),
                novice=(
                    "This line takes the worst moment of the day for "
                    "the second counter. It counts teams that asked for "
                    "processors inside their own share and were left "
                    "waiting with none being freed. That happens when "
                    "teams may borrow and nothing is ever taken back."
                ),
                expert="Peak of guaranteesViolated. Non-zero when borrowing has no reclaim.",
            ),
        ),
        _nlp_served(5),
        Criterion(
            id="robotics-served", label="Robotics' workloads wait",
            metric="roboticsWaitMinutes", op="<=", threshold=5, unit="min",
            explain_id="reclaim", equation=_EQ["reclaim"],
            why=L(
                standard=(
                    "A reclaim evicts from the project furthest over "
                    "its quota. A project left with too little quota "
                    "runs its ordinary workloads over quota and becomes "
                    "the victim, and its evicted workloads wait for "
                    "capacity to come back."
                ),
                novice=(
                    "When processors are taken back, they come from the "
                    "team that has borrowed the most. A team whose "
                    "share is too small is borrowing all the time just "
                    "to do its normal work, so it is the one that gets "
                    "stopped, and its jobs then wait for hours."
                ),
                expert="Victims come from the project most over quota; under-quota'd projects are exposed.",
            ),
        ),
        Criterion(
            id="one-eviction", label="Workloads evicted",
            metric="evictions", op="<=", threshold=1, unit="evictions",
            explain_id="reclaim", equation=_EQ["reclaim"],
            why=L(
                standard=(
                    "Whole workloads are evicted until the request is "
                    "covered. One large over-quota workload covers it "
                    "in one eviction. Several small ones are each "
                    "stopped, and each loses its own unsaved work."
                ),
                novice=(
                    "The scheduler stops whole jobs until it has freed "
                    "enough processors. If one big borrowing job covers "
                    "the need, only that job is stopped. If the "
                    "borrowers are several small jobs, each of them is "
                    "stopped and each loses its own unsaved work."
                ),
                expert="Gangs are evicted whole until the need is covered; small victims multiply.",
            ),
        ),
        _little_lost(80),
    ],
    objective=Objective(
        label="Work lost to evictions", metric="lostGpuMinutes",
        direction="minimize", par=0, worst=80, unit="GPU-min",
        explain_id="lost-work", equation=_EQ["lost-work"],
    ),
    hints=[
        L(
            standard=(
                "Step to the afternoon request and read NLP's "
                "fine-tuning in the workload table. It says whether the "
                "pending workload is inside its quota or would be over "
                "it."
            ),
            novice=(
                "Play the day to the afternoon request and find the "
                "language team's fine-tuning job in the table of jobs. "
                "The table says whether the waiting job is inside its "
                "team's share or would go past it."
            ),
            expert="At the request step, check whether n-finetune is entitled.",
        ),
        L(
            standard=(
                "A request is entitled when the project's allocation "
                "plus the request fits its quota. Quota given to NLP "
                "has to come from somewhere, and the project you take "
                "it from becomes the one running over quota when the "
                "reclaim comes."
            ),
            novice=(
                "A job has a right to run when it fits inside what is "
                "left of its team's share. To give the language team a "
                "bigger share you must take from another team. The "
                "team you take from will then be the one borrowing, "
                "and the one that gets stopped."
            ),
            expert="Raise NLP's quota to cover its gangs; the donor becomes the reclaim's victim.",
        ),
        L(
            standard=(
                "Size each quota to the workloads the project cannot "
                "afford to have interrupted, and let the largest "
                "interruptible workload be the single borrower. Then "
                "set its checkpoint interval so the eviction finds it "
                "freshly saved."
            ),
            novice=(
                "Give each team a share that covers the jobs it cannot "
                "afford to have stopped. Leave one big job that can be "
                "stopped as the only borrower. Then choose how often "
                "that job saves, so that it has only just saved when "
                "it is stopped."
            ),
            expert="Quotas cover the uninterruptible gangs; one large borrower; align its checkpoint.",
        ),
    ],
    start=_SQUEEZED.model_dump(by_alias=True),
)


LABS: list[Lab] = [LOSE_LESS, BEST_FENCE, GUARANTEE]
LABS_BY_ID: dict[str, Lab] = {lab.id: lab for lab in LABS}


# --- answers and cheap tricks (never served) ---------------------------------

REFERENCE_SOLUTIONS: dict[str, Scenario] = {
    LOSE_LESS.id: Scenario(sweep_checkpoint_minutes=50),
    BEST_FENCE.id: Scenario(policy="static", vision_quota=20, nlp_quota=2),
    GUARANTEE.id: Scenario(vision_quota=12, nlp_quota=12, sweep_checkpoint_minutes=50),
}

_NOTHING = Scenario(workloads=[])
_NO_SWEEP = [w for w in _DAY.workloads if w != "v-sweep"]

GAMING_ATTEMPTS: dict[str, dict[str, Scenario]] = {
    LOSE_LESS.id: {
        "zero load": _NOTHING,
        "withdraw the sweep": Scenario(workloads=_NO_SWEEP),
        "never reclaim": Scenario(policy="noreclaim"),
        "fence the borrower out": Scenario(policy="static"),
        "take nlp's quota away": Scenario(vision_quota=20, nlp_quota=4),
        "make robotics the victim": Scenario(vision_quota=12, nlp_quota=20),
    },
    BEST_FENCE.id: {
        "zero load": _NOTHING,
        "take the fence down": Scenario(policy="reclaim"),
        "borrow and never return": Scenario(policy="noreclaim"),
        "everything to vision": Scenario(policy="static", vision_quota=32, nlp_quota=0),
    },
    GUARANTEE.id: {
        "zero load": _NOTHING,
        "never reclaim": Scenario(policy="noreclaim", sweep_checkpoint_minutes=50),
        "put the fence up": Scenario(policy="static"),
        "withdraw the fine-tuning": Scenario(
            vision_quota=20, nlp_quota=4,
            workloads=[w for w in _DAY.workloads if w != "n-finetune"],
        ),
        "quota for nlp from robotics": Scenario(
            vision_quota=20, nlp_quota=12, sweep_checkpoint_minutes=50,
        ),
        "fair quotas, stale checkpoint": Scenario(vision_quota=12, nlp_quota=12),
    },
}


def grade_scenario(lab_id: str, scenario: Scenario) -> LabResult:
    """Run the scheduler on the reader's scenario and grade the day.

    Pure and deterministic. Raises ``KeyError`` for an unknown lab id
    (``main.py`` turns that into a 404).
    """
    lab = LABS_BY_ID[lab_id]
    trace = simulate_scenario(scenario)
    metrics = measure(scenario, trace, scenario_summary(scenario))
    return grade(lab, metrics)
