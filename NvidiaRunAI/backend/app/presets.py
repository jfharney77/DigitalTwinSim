"""The equations the graded labs test, and the default scenario.

Pure data, like the engine: no FastAPI, no IO. Each equation is a rule the
engine's scheduler already follows or a ledger it already keeps;
``tests/test_labs.py`` checks the ones that quote arithmetic against the
engine.
"""

from __future__ import annotations

from .leveling import L
from .models import Explain, Scenario

#: The happy path's own day.
DEFAULT_SCENARIO = Scenario()

EXPLAINS: list[Explain] = [
    Explain(
        id="work-rate",
        title="Delivered work",
        equation="work rate = useful GPU-minutes ÷ minutes in the day",
        explanation=L(
            standard=(
                "A GPU-minute is useful when a workload ran on it and "
                "kept the result. Minutes a GPU stood idle, minutes of "
                "work an eviction threw away, and the minute an evicted "
                "workload spends stopping are not useful. Dividing by the "
                "length of the day gives the average number of GPUs doing "
                "work that counted. It is an illustrative measure."
            ),
            novice=(
                "A graphics processor has done something useful when a "
                "job ran on it and kept what it produced. Time it stood "
                "free does not count, and neither does work that was "
                "thrown away when a job was stopped. Add up all the "
                "useful minutes and divide by the length of the day, and "
                "you get how many processors were doing real work on "
                "average. A pool with no jobs scores zero. The figure is "
                "a yardstick for this model, not a measurement."
            ),
            expert="Kept GPU-minutes ÷ elapsed. Idle, lost and terminating minutes earn nothing.",
        ),
    ),
    Explain(
        id="entitlement",
        title="What a quota guarantees",
        equation="entitled when allocated + request ≤ deserved quota",
        explanation=L(
            standard=(
                "A pending workload is entitled when it fits inside what "
                "is left of its project's deserved quota. Entitled "
                "requests are allocated before anything else, and under "
                "Run:ai's policy the scheduler reclaims borrowed GPUs "
                "for them when none are idle. A request beyond the quota "
                "has no such claim: it runs only on GPUs nobody is using."
            ),
            novice=(
                "Each team is promised a number of graphics processors. "
                "A job that fits inside what is left of its team's "
                "promise has a right to run. Those jobs are placed "
                "first, and if every processor is busy the scheduler "
                "takes some back from a team that borrowed them. A job "
                "that would take its team past the promise has no such "
                "right. It may run only on processors that are standing "
                "free."
            ),
            expert="In-quota requests are entitled: allocated first, reclaimed for. Over-quota requests are not.",
        ),
    ),
    Explain(
        id="fence",
        title="What a fence strands",
        equation="idle while jobs wait = idle GPUs that a pending workload would fit on",
        explanation=L(
            standard=(
                "Under a static partition a project may use its quota "
                "and nothing more. A workload beyond the quota stays "
                "pending even when another project's GPUs are idle. The "
                "counter adds up idle GPUs that a waiting workload would "
                "fit on, counting a workload only if all of its GPUs fit, "
                "because a gang starts together or not at all."
            ),
            novice=(
                "If each team's share is a fence, a team can never use "
                "more than its share. A job that needs more has to "
                "wait, even while another team's processors are doing "
                "nothing. This counter adds up the free processors that "
                "a waiting job could have used. A job only counts if "
                "all the processors it needs are free, because a job "
                "starts on all of them together or not at all."
            ),
            expert="Static partition: over-quota work pends beside idle GPUs. Gangs count whole.",
        ),
    ),
    Explain(
        id="quota-ledger",
        title="Borrowing is lending",
        equation="borrowed + idle = unused quota",
        explanation=L(
            standard=(
                "The quotas add up to the pool, so every GPU a project "
                "is not using inside its quota is either idle or on loan "
                "to a project running over quota. Moving quota between "
                "projects changes who is the lender and who is the "
                "borrower. It does not change how many GPUs there are."
            ),
            novice=(
                "The three shares add up to the whole pool. So any "
                "processor that a team is promised and is not using is "
                "in one of two places: standing free, or lent to a team "
                "that wanted more than its share. Changing the shares "
                "changes who lends and who borrows. It does not create "
                "any processors."
            ),
            expert="Quotas sum to the pool, so over-quota + idle = unused quota on every step.",
        ),
    ),
    Explain(
        id="reclaim",
        title="Who pays for a reclaim",
        equation="victim = the project furthest over quota, then lowest priority, then most recently started",
        explanation=L(
            standard=(
                "When an entitled request finds no idle GPUs, the "
                "scheduler evicts preemptible workloads that are running "
                "over quota in other projects until the request is "
                "covered. Whole workloads are evicted. A project that "
                "stays inside its quota is never a victim, so the quotas "
                "decide who is exposed. The order is this twin's "
                "simplification of KAI Scheduler's."
            ),
            novice=(
                "When a team with a right to processors finds none "
                "free, the scheduler stops jobs belonging to teams that "
                "borrowed. It starts with the team that borrowed the "
                "most, and it stops whole jobs, never parts of one. A "
                "team that stayed inside its own share is never "
                "touched. So the shares decide who is at risk of being "
                "stopped."
            ),
            expert="Evicts whole preemptible over-quota workloads, most over quota first. In-quota work is safe.",
        ),
    ),
    Explain(
        id="lost-work",
        title="What an eviction throws away",
        equation="lost GPU-minutes = (minutes run mod checkpoint interval) × GPUs",
        explanation=L(
            standard=(
                "An evicted workload keeps what its last periodic "
                "checkpoint saved and loses the minutes it ran since. "
                "The loss is those minutes times the workload's GPUs. A "
                "checkpoint that lands just before the eviction makes "
                "the loss small; the eviction time is not something a "
                "borrower chooses. The intervals are illustrative."
            ),
            novice=(
                "A job saves its progress every so often. That saved "
                "copy is called a checkpoint. If the job is stopped, it "
                "can pick up later from the last checkpoint, and it "
                "loses whatever it did after that. The loss is the "
                "minutes since the last checkpoint multiplied by the "
                "number of processors the job was using. Saving more "
                "often usually means less to lose."
            ),
            expert="Loss = progress since the last checkpoint × gang size.",
        ),
    ),
    Explain(
        id="owner-wait",
        title="How long an owner waits",
        equation="wait = minutes a workload spends pending after it is submitted",
        explanation=L(
            standard=(
                "With reclaim, an entitled request waits for one "
                "eviction, a minute in this twin. Without reclaim, or "
                "when the request is beyond its project's quota, it "
                "waits until a running workload finishes and frees "
                "enough GPUs for the whole gang."
            ),
            novice=(
                "A job waits from the moment it is sent in until it "
                "starts. If its team has a right to the processors and "
                "the scheduler can take them back, the wait is about a "
                "minute. If not, the job has to wait until some other "
                "job finishes and frees enough processors for all of it "
                "at once, which can take hours."
            ),
            expert="Entitled + reclaim: one eviction. Otherwise until capacity frees for the gang.",
        ),
    ),
]

EXPLAINS_BY_ID = {e.id: e for e in EXPLAINS}
