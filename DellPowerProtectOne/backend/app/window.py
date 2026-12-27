"""What one update window costs a backup schedule (DCI-179).

Pure arithmetic: no IO, no clock, no randomness. The twin's ``update`` step
says one click updates both halves. This module asks the question beside it:
while that update runs, which backup jobs miss their recovery point?

The model
---------

A policy starts a job every ``T`` minutes, each job runs ``d`` minutes, and
the policy promises a recovery point objective ``R >= T``. During an update
window ``[s, s + W)`` no job starts. A job due inside it waits for the window
to close:

* **breach**: due at ``t`` in ``[s, s + W)`` and ``s + W - t > R - T``
  (deferred by more than its slack);
* **interruption**: a run ``[t, t + d)`` already under way when the window
  opens, ``t < s < t + d``. A job due exactly at ``s`` is deferred, not
  interrupted.

The invisibility rule
---------------------

For ``d <= T <= R``, a window costs one policy nothing somewhere in the day if
and only if ``W <= R - d``.

*If.* Open the window as a run ends, ``s = t0 + d``. The next job is due at
``t0 + T``. It waits ``s + W - (t0 + T) = d + W - T``, which is at most
``R - T`` exactly when ``W <= R - d``. Later jobs wait less.

*Only if.* Take ``W > R - d``. A window that opens during a run interrupts it.
Otherwise it opens with ``s >= t0 + d`` and ``s <= t0 + T`` for the last job
``t0`` started before it, so ``s + W > t0 + R >= t0 + T``: the job due at
``t0 + T`` falls inside and waits ``s + W - t0 - T >= d + W - T > R - T``.

The rule is per policy. A mix needs one start time that suits every policy at
once, which :func:`best_start` searches for minute by minute.

What a window does to jobs is this model's assumption. Dell has published no
update duration for PowerProtect One and nothing on whether jobs queue or fail
during it. Dell's upgrade article for Data Manager, one of the two halves,
says the update stops and removes most running jobs and puts the system into
maintenance mode. Every duration and objective below is illustrative.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable

from twinkit.models import CamelModel

DAY_MIN = 1440


@dataclass(frozen=True)
class Policy:
    name: str
    count: int
    period_min: int
    rpo_min: int
    run_min: int
    offset_min: int = 0


#: The illustrative mix.
POLICIES: tuple[Policy, ...] = (
    Policy("hourly", 300, 60, 90, 20),
    Policy("every four hours", 100, 240, 300, 40),
    Policy("daily at 22:00", 50, 1440, 1800, 180, 22 * 60),
)

#: Update times for each half, minutes. Estimates: none is published.
SCHEDULER_MIN = 45
STORE_MIN = 30


def invisible(p: Policy, window_min: int) -> bool:
    """Can a window of this length be placed so this policy loses nothing?"""
    return window_min <= p.rpo_min - p.run_min


def due_times(p: Policy, horizon_min: int = DAY_MIN) -> list[int]:
    """When the policy's jobs are due in one repeat of the schedule."""
    return list(range(p.offset_min % p.period_min, horizon_min, p.period_min))


def cost(policies: Iterable[Policy], start_min: int, window_min: int) -> tuple[int, int]:
    """(jobs that miss their objective, runs cut off) for one window. Periods
    are taken to divide a day, so the day's schedule repeats."""
    breached = interrupted = 0
    for p in policies:
        slack = p.rpo_min - p.period_min
        for t in due_times(p):
            # Minutes from the window opening to this job falling due, and from
            # the job's latest start to the window opening.
            ahead = (t - start_min) % DAY_MIN
            since = (start_min - t) % DAY_MIN
            # A job due several days' worth of window later repeats.
            while ahead < window_min:
                if window_min - ahead > slack:
                    breached += p.count
                ahead += DAY_MIN
            if 0 < since < p.run_min:
                interrupted += p.count
    return breached, interrupted


@lru_cache(maxsize=256)
def _search(policies: tuple[Policy, ...], window_min: int) -> tuple[tuple[int, int], ...]:
    return tuple(cost(policies, s, window_min) for s in range(DAY_MIN))


def best_start(policies: Iterable[Policy], window_min: int) -> tuple[int, int, int]:
    """(start minute, breached, interrupted): fewest jobs affected, then fewest
    runs cut off (a late job still runs; a cut one has to start again), then
    earliest in the day."""
    costs = _search(tuple(policies), window_min)
    s = min(range(DAY_MIN), key=lambda i: (sum(costs[i]), costs[i][1], i))
    return s, costs[s][0], costs[s][1]


def worst_start(policies: Iterable[Policy], window_min: int) -> tuple[int, int, int]:
    """The same for the start that affects the most jobs."""
    costs = _search(tuple(policies), window_min)
    s = max(range(DAY_MIN), key=lambda i: (sum(costs[i]), costs[i][0], -i))
    return s, costs[s][0], costs[s][1]


def uniform_expectation(policies: Iterable[Policy], window_min: int) -> float:
    """Expected breaches if each policy's jobs were spread evenly over its
    period. Interruptions are not counted."""
    return sum(
        p.count * max(0, window_min - (p.rpo_min - p.period_min)) / p.period_min
        for p in policies
    )


def combined_window(first_min: int, second_min: int, overlap_min: int = 0) -> int:
    """One window covering both halves, less any time they update together."""
    overlap = max(0, min(overlap_min, first_min, second_min))
    return first_min + second_min - overlap


def clock(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


# --- what the wire carries ----------------------------------------------------


class PolicyRow(CamelModel):
    name: str
    count: int
    period_min: int
    rpo_min: int
    run_min: int
    longest_invisible_window_min: int
    hidden_from_combined: bool


class PlanRow(CamelModel):
    id: str
    label: str
    window_min: int
    best_start: str
    best_breached: int
    best_interrupted: int
    worst_start: str
    worst_breached: int
    worst_interrupted: int
    staggered_breaches: float


class SourceRef(CamelModel):
    label: str
    url: str


class UpdateWindowResponse(CamelModel):
    scheduler_min: int
    store_min: int
    overlap_min: int
    combined_min: int
    policies: list[PolicyRow]
    plans: list[PlanRow]
    rule: str
    note: str
    source: SourceRef


SOURCE = SourceRef(
    label=(
        "Dell KB 000323604, PowerProtect Data Manager upgrade best practices "
        "(Data Manager, not PowerProtect One)"
    ),
    url=(
        "https://www.dell.com/support/kbdoc/en-ca/000323604/powerprotect-data-manager-upgrade-best-practices-and-recommendations"
    ),
)


def answer(scheduler_min: int = SCHEDULER_MIN, store_min: int = STORE_MIN,
           overlap_min: int = 0, policies: tuple[Policy, ...] = POLICIES,
           rule: str = "", note: str = "") -> UpdateWindowResponse:
    both = combined_window(scheduler_min, store_min, overlap_min)

    def plan(plan_id: str, label: str, window: int) -> PlanRow:
        s, b, i = best_start(policies, window)
        ws, wb, wi = worst_start(policies, window)
        return PlanRow(
            id=plan_id, label=label, window_min=window,
            best_start=clock(s), best_breached=b, best_interrupted=i,
            worst_start=clock(ws), worst_breached=wb, worst_interrupted=wi,
            staggered_breaches=round(uniform_expectation(policies, window), 2),
        )

    return UpdateWindowResponse(
        scheduler_min=scheduler_min,
        store_min=store_min,
        overlap_min=scheduler_min + store_min - both,
        combined_min=both,
        policies=[
            PolicyRow(
                name=p.name, count=p.count, period_min=p.period_min,
                rpo_min=p.rpo_min, run_min=p.run_min,
                longest_invisible_window_min=p.rpo_min - p.run_min,
                hidden_from_combined=invisible(p, both),
            )
            for p in policies
        ],
        plans=[
            plan("scheduler", "Separate products: scheduler alone", scheduler_min),
            plan("store", "Separate products: store alone", store_min),
            plan("both", "One platform: both in one window", both),
        ],
        rule=rule,
        note=note,
        source=SOURCE,
    )
