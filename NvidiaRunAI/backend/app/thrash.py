"""An owner that keeps coming back (TI-054). Pure, integer minutes.

The trace has one reclaim. Here the owner takes the borrowed GPUs again and
again: a job arrives ``period - owner_minutes`` minutes after the last one
finished and holds the GPUs for ``owner_minutes``. With no minimum runtime
that is exactly "every ``period`` minutes". In the window between two owner
jobs the borrower (the day's hyperparameter sweep) restarts for ``restart``
minutes, then works and saves every ``checkpoint`` minutes. Work since the
last completed save is thrown away at the reclaim, so one window of ``x``
minutes keeps

    checkpoint * floor((x - restart) / checkpoint)

minutes of work, and nothing at all when ``x < restart + checkpoint``. A save
that completes on the minute of the reclaim counts, and a periodic save takes
no time, as in the default day.

``min_runtime``: the owner's job waits until the borrower has held its GPUs
that long, so ``x = max(period - owner_minutes, min_runtime)``. Because the
next owner job is timed from the end of this one, the wait does not pile up.

``grace``: minutes of warning the borrower gets to save on the exit signal.
0 is off. A save needs ``CHECKPOINT_WRITE_MINUTES``; with enough grace all
work since the restart is kept, with too little the grace passes and nothing
extra is written. Either way the owner waits while the borrower holds on.

A strictly periodic owner is a worst case. Every duration here is an
estimate chosen for the twin.

The settings named in the captions were read on 2026-12-12:
KAI Scheduler's queue fields
https://pkg.go.dev/github.com/kai-scheduler/KAI-scheduler/pkg/apis/scheduling/v2
Run:ai's node-pool minimum guaranteed runtime
https://run-ai-docs.nvidia.com/self-hosted/2.23/getting-started/whats-new/whats-new-2-23
and its 30-second grace period, 5 minutes at most, with a save-on-exit hook
https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/workloads-in-nvidia-run-ai/using-training/checkpointing-preemptible-workloads
"""

from __future__ import annotations

from .checkpoint_day import CHECKPOINT_WRITE_MINUTES
from .engine import _DEMAND, SWEEP_ID, TICKS, clock
from .leveling import L
from .models import (
    ThrashInput,
    ThrashResponse,
    ThrashSegment,
    ThrashSweepPoint,
)

#: The twin's day, 07:00 to 20:00.
DAY_MINUTES = TICKS[-1]

#: The borrower: the day's sweep, by its own workload row.
_SWEEP = next(row for row in _DEMAND if row[0] == SWEEP_ID)
BORROWER_NAME = _SWEEP[1]
BORROWER_GPUS = _SWEEP[4]

#: The minimum runtimes the plot covers.
SWEEP_MIN_RUNTIMES = tuple(range(0, 121))


def periodic_saved(minutes: int, restart: int, checkpoint: int) -> int:
    """Minutes of work periodic saves keep out of ``minutes`` of holding."""
    return checkpoint * max(0, (minutes - restart) // checkpoint)


def window_terms(q: ThrashInput) -> dict:
    """The closed form for one window, from the borrower's start to the next."""
    owner_window = q.period - q.owner_minutes
    held = max(owner_window, q.min_runtime)
    signalled = q.grace > 0 and held > q.restart
    hold = min(q.grace, CHECKPOINT_WRITE_MINUTES) if signalled else 0
    exit_saves = signalled and q.grace >= CHECKPOINT_WRITE_MINUTES
    saved = (
        held - q.restart if exit_saves
        else periodic_saved(held, q.restart, q.checkpoint)
    )
    return dict(
        owner_window=owner_window, held=held, hold=hold,
        exit_saves=exit_saves, saved=saved,
        cycle=held + hold + q.owner_minutes,
        owner_wait=held + hold - owner_window,
    )


def day_totals(q: ThrashInput) -> dict:
    """The closed form for the whole day: whole windows, then the part of one
    that is cut off at 20:00."""
    t = window_terms(q)
    whole, rest = divmod(DAY_MINUTES, t["cycle"])
    evicted_at = t["held"] + t["hold"]
    tail = (
        t["saved"] if rest >= evicted_at
        else periodic_saved(min(rest, t["held"]), q.restart, q.checkpoint)
    )
    owner_minutes = whole * q.owner_minutes + max(0, rest - evicted_at)
    jobs = whole + (1 if rest > evicted_at else 0)
    return dict(
        t,
        saved_minutes=whole * t["saved"] + tail,
        owner_minutes=owner_minutes,
        borrower_minutes=DAY_MINUTES - owner_minutes,
        owner_jobs=jobs,
    )


def segments(q: ThrashInput) -> list[ThrashSegment]:
    """The day as a strip: what the sweep's GPUs are doing, minute ranges."""
    t = window_terms(q)
    out: list[ThrashSegment] = []

    def add(kind: str, start: int, end: int, window: int) -> None:
        end = min(end, DAY_MINUTES)
        if end > start:
            out.append(ThrashSegment(
                kind=kind, start=start, end=end, window=window,
                start_clock=clock(start), gpus_allocated=BORROWER_GPUS,
            ))

    start, window = 0, 1
    while start < DAY_MINUTES:
        held, hold = t["held"], t["hold"]
        complete = DAY_MINUTES - start >= held + hold
        kept = (
            t["saved"] if complete
            else periodic_saved(
                min(DAY_MINUTES - start, held), q.restart, q.checkpoint
            )
        )
        work = start + min(q.restart, held)
        add("restart", start, work, window)
        add("saved", work, work + kept, window)
        add("lost" if complete else "open", work + kept, start + held, window)
        add("write", start + held, start + held + hold, window)
        add("owner", start + held + hold, start + t["cycle"], window)
        start += t["cycle"]
        window += 1
    return out


def sweep(q: ThrashInput) -> list[ThrashSweepPoint]:
    """Both sides of a minimum runtime: what the borrower keeps and what the
    owner waits, everything else as asked."""
    points = []
    for m in SWEEP_MIN_RUNTIMES:
        d = day_totals(q.model_copy(update={"min_runtime": m}))
        points.append(ThrashSweepPoint(
            min_runtime=m,
            saved_minutes_per_window=d["saved"],
            saved_gpu_minutes=d["saved_minutes"] * BORROWER_GPUS,
            saved_share=round(d["saved_minutes"] / DAY_MINUTES, 4),
            owner_wait_minutes=d["owner_wait"],
        ))
    return points


# --- captions ----------------------------------------------------------------
# No numbers in them: the figures are served beside them, and a fixed set of
# sentences keeps the reading-level registry bounded.

_INTRO = L(
    standard=(
        "The day above has one reclaim. Here the owner comes back again and "
        "again, and the sweep has only the gap between two owner jobs to "
        "restart, work and save. What it has not saved when the next job "
        "arrives is thrown away."
    ),
    novice=(
        "The day above takes the borrowed GPUs (the graphics processors) "
        "back once. Here the team that owns them asks for them over and over. "
        "Between two of those requests the borrowing job has to start up "
        "again, do some work and write that work to disk. A written copy is "
        "called a checkpoint. Anything not yet written when the owner returns "
        "is lost."
    ),
    plain=(
        "Above, the GPUs are taken back once. Here the owner asks again and "
        "again. In each gap the borrowing job starts up, works and saves. "
        "Work it has not saved when the owner returns is lost."
    ),
    technical=(
        "A periodic owner reclaims repeatedly. Each gap must cover restart "
        "plus at least one checkpoint interval; progress since the last "
        "checkpoint is discarded on eviction."
    ),
    expert="Periodic reclaim; work past the last checkpoint is discarded.",
)

_NOTHING = L(
    standard=(
        "Nothing is saved all day, while the GPUs read as allocated the whole "
        "time. The gap is shorter than the restart plus one checkpoint "
        "interval, so every window ends before the first save."
    ),
    novice=(
        "All day, not one minute of the borrowing job's work survives, yet a "
        "dashboard would show the graphics processors as busy the whole time. "
        "Each gap is too short: the job has to start up and then run a full "
        "stretch before its first save, and the owner returns before that."
    ),
    plain=(
        "The borrowing job keeps nothing all day, though its GPUs look busy. "
        "Each gap ends before the job reaches its first save."
    ),
    technical=(
        "Zero goodput at full allocation: the held window is under restart + "
        "checkpoint interval, so no checkpoint ever completes."
    ),
    expert="Window < R + k: allocated, zero goodput.",
)

_SOMETHING = L(
    standard=(
        "Each window keeps whole checkpoint intervals only. The restart and "
        "the stretch after the last save are GPU time that reads as allocated "
        "and saves nothing."
    ),
    novice=(
        "The borrowing job keeps only the work it finished and saved in full "
        "stretches. The time spent starting up, and the work done after the "
        "last save, is gone, even though the graphics processors looked busy "
        "during all of it."
    ),
    plain=(
        "Only fully saved stretches of work survive. Start-up time and work "
        "after the last save are lost, though the GPUs looked busy."
    ),
    technical=(
        "Kept work is quantised to checkpoint intervals; restart overhead and "
        "the unsaved remainder are allocated, non-productive GPU time."
    ),
    expert="Goodput quantised to k; restart and tail are allocated waste.",
)

_KEPT_ON_EXIT = L(
    standard=(
        "The save on exit keeps everything done since the restart, so no work "
        "is thrown away. The restarts and the writes are still GPU time that "
        "reads as allocated and saves nothing."
    ),
    novice=(
        "Because the borrowing job saves as it is stopped, none of its work is "
        "lost. It still spends time starting up again and writing to disk, and "
        "the graphics processors look busy during that time although nothing "
        "new gets done."
    ),
    plain=(
        "No work is lost, thanks to the save on the way out. Starting up and "
        "saving still use GPU time that produces nothing."
    ),
    technical=(
        "Exit checkpoint leaves no unsaved remainder; allocated, "
        "non-productive GPU time is restart plus write."
    ),
    expert="No tail loss; waste = restarts + writes.",
)

_MIN_OFF = L(
    standard=(
        "No minimum runtime: the owner gets its GPUs the moment it asks. KAI "
        "Scheduler has a queue setting, reclaimMinRuntime, and Run:ai a "
        "node-pool minimum guaranteed runtime for preemptible workloads."
    ),
    novice=(
        "Here the owner never waits. A scheduler can be told to let a "
        "borrowing job run for a minimum time before anyone may take its "
        "graphics processors away. The open-source KAI Scheduler calls its "
        "setting reclaimMinRuntime, and Run:ai offers a minimum guaranteed "
        "runtime on a group of servers."
    ),
    plain=(
        "The owner does not wait. KAI Scheduler (reclaimMinRuntime) and "
        "Run:ai (a minimum guaranteed runtime) can make it wait so the "
        "borrower gets longer."
    ),
    technical=(
        "Minimum runtime off; reclaim is immediate. See KAI's queue "
        "reclaimMinRuntime and Run:ai's node-pool minimum guaranteed runtime."
    ),
    expert="reclaimMinRuntime unset; reclaim immediate.",
)

_MIN_SHORT = L(
    standard=(
        "The minimum runtime is no longer than the gap the borrower already "
        "had, so it changes nothing: neither the work kept nor the owner's "
        "wait."
    ),
    novice=(
        "The minimum running time you chose is shorter than the gap the "
        "borrowing job was getting anyway. It never comes into play, so the "
        "owner waits no longer and the borrower keeps no more."
    ),
    plain=(
        "This minimum is shorter than the gap that was already there, so it "
        "changes nothing."
    ),
    technical=(
        "Minimum runtime does not exceed the natural window; it never binds."
    ),
    expert="Min runtime non-binding.",
)

_MIN_BINDS = L(
    standard=(
        "The owner now waits until the borrower has run the minimum. The work "
        "kept per window never falls as the minimum rises, but it moves in "
        "steps of one checkpoint interval, so the share of the day kept can "
        "fall between steps: minutes past the last save are thrown away too."
    ),
    novice=(
        "The owner now has to wait while the borrowing job finishes its "
        "guaranteed minimum time. A longer minimum never makes one gap save "
        "less. But work is only kept in whole saved stretches, so a slightly "
        "longer minimum can just add time that is thrown away, and over the "
        "day the borrower then keeps less."
    ),
    plain=(
        "The owner waits for the minimum to pass. Each gap saves at least as "
        "much as before, but a longer gap that adds no extra save just wastes "
        "time, so the day's total can drop."
    ),
    technical=(
        "Minimum runtime binds. Saved work per window is a non-decreasing "
        "step function of it; goodput per unit time is a sawtooth, peaking "
        "where the window equals restart plus a multiple of the interval."
    ),
    expert="Binds; per-window saves step up, goodput sawtooths.",
)

_MIN_BINDS_ON_EXIT = L(
    standard=(
        "The owner now waits until the borrower has run the minimum. With the "
        "save on exit, every extra minute held is work kept, so a longer "
        "minimum trades owner wait for borrower work."
    ),
    novice=(
        "The owner now has to wait while the borrowing job finishes its "
        "guaranteed minimum time. Because the job saves as it is stopped, all "
        "of that extra time counts, so the borrower gains what the owner "
        "waits for."
    ),
    plain=(
        "The owner waits for the minimum to pass, and the borrower keeps the "
        "extra work because it saves on the way out."
    ),
    technical=(
        "Minimum runtime binds; with a completing exit checkpoint the held "
        "window converts to saved work with no quantisation."
    ),
    expert="Binds; exit save removes the sawtooth.",
)

_GRACE_OFF = L(
    standard=(
        "Save on exit is off. Run:ai gives a preempted workload 30 seconds by "
        "default, up to 5 minutes, and a signal to save on; 30 seconds is "
        "less than this twin's 2-minute write."
    ),
    novice=(
        "The borrowing job gets no chance to save when it is stopped. Run:ai "
        "can warn a job first. The warning lasts 30 seconds unless someone "
        "lengthens it, at most to 5 minutes, and the job has to be written to "
        "save when warned. This twin assumes a save takes 2 minutes, so 30 "
        "seconds would not be enough."
    ),
    plain=(
        "No save on the way out. Run:ai's warning is 30 seconds unless raised "
        "(up to 5 minutes), too short for the 2-minute save assumed here."
    ),
    technical=(
        "Exit checkpoint off. Run:ai grace period: 30 s default, 5 min cap, "
        "with a signal hook; the default is under the assumed 2 min write."
    ),
    expert="No exit checkpoint; default 30 s grace < 2 min write.",
)

_GRACE_SHORT = L(
    standard=(
        "The grace period is shorter than the write, so the save is cut off: "
        "the owner waits for the grace and the borrower keeps nothing extra."
    ),
    novice=(
        "The job was warned and started to save, but the warning ran out "
        "before the save finished. The owner waited, and the borrowing job "
        "kept no more than before."
    ),
    plain=(
        "The warning is too short to finish saving. The owner waits and "
        "nothing extra is kept."
    ),
    technical=(
        "Grace under write time: the exit checkpoint is killed; cost without "
        "benefit."
    ),
    expert="Grace < write: pure delay.",
)

_GRACE_SAVES = L(
    standard=(
        "The grace period covers the write, so the work since the restart is "
        "kept at every reclaim. The owner waits for the write, and only the "
        "restart is wasted. This needs a training script that saves on the "
        "exit signal."
    ),
    novice=(
        "The warning is long enough for the borrowing job to save before it "
        "is stopped, so it loses no work, only the time spent starting up "
        "again. The owner waits a little for the save. This only works if the "
        "job's own code saves when warned."
    ),
    plain=(
        "There is time to save on the way out, so only start-up time is "
        "wasted. The job's code has to do the saving."
    ),
    technical=(
        "Exit checkpoint completes: losses shrink to restart overhead plus "
        "the write. Requires signal handling in the workload."
    ),
    expert="Exit checkpoint lands; waste = restart + write.",
)

_GUARANTEE = L(
    standard=(
        "The quota still holds: every owner job gets its GPUs. A minimum "
        "runtime or a grace period delays it by a stated amount you chose. A "
        "strictly periodic owner is a worst case, and every duration here is "
        "an estimate."
    ),
    novice=(
        "The promise to the owning team is not broken: each of its jobs still "
        "gets the graphics processors, at worst after a wait that an "
        "administrator chose. An owner that returns like clockwork is the "
        "hardest case for a borrower, and the times used here are guesses."
    ),
    plain=(
        "The owner still gets its GPUs every time, after at most the wait you "
        "set. A clockwork owner is the worst case, and the times are "
        "estimates."
    ),
    technical=(
        "The guarantee holds; reclaim is delayed by at most the configured "
        "minimum runtime and grace. Periodic owner is adversarial; inputs are "
        "estimates."
    ),
    expert="Guarantee intact; bounded delay. Worst-case arrivals, estimates.",
)


def thrash(q: ThrashInput) -> ThrashResponse:
    """The day against a periodic owner: closed-form totals, the strip, and
    the sweep over minimum runtimes."""
    d = day_totals(q)
    strip = segments(q)

    def minutes(kind: str) -> int:
        return sum(s.end - s.start for s in strip if s.kind == kind)

    g = BORROWER_GPUS
    if q.min_runtime == 0:
        min_caption = _MIN_OFF
    elif q.min_runtime <= d["owner_window"]:
        min_caption = _MIN_SHORT
    elif d["exit_saves"]:
        min_caption = _MIN_BINDS_ON_EXIT
    else:
        min_caption = _MIN_BINDS
    if not d["saved_minutes"]:
        verdict = _NOTHING
    elif d["exit_saves"]:
        verdict = _KEPT_ON_EXIT
    else:
        verdict = _SOMETHING
    if d["exit_saves"]:
        grace_caption = _GRACE_SAVES
    elif d["hold"]:
        grace_caption = _GRACE_SHORT
    else:
        grace_caption = _GRACE_OFF
    return ThrashResponse(
        inputs=q,
        borrower_name=BORROWER_NAME,
        borrower_gpus=g,
        day_minutes=DAY_MINUTES,
        write_minutes=CHECKPOINT_WRITE_MINUTES,
        owner_window_minutes=d["owner_window"],
        held_minutes=d["held"],
        first_save_minutes=q.restart + q.checkpoint,
        saved_minutes_per_window=d["saved"],
        cycle_minutes=d["cycle"],
        owner_jobs=d["owner_jobs"],
        owner_wait_minutes_per_job=d["owner_wait"],
        owner_wait_minutes_total=d["owner_wait"] * d["owner_jobs"],
        borrower_gpu_minutes=d["borrower_minutes"] * g,
        owner_gpu_minutes=d["owner_minutes"] * g,
        saved_gpu_minutes=d["saved_minutes"] * g,
        busy_gpu_minutes_that_saved_nothing=(
            (d["borrower_minutes"] - d["saved_minutes"]) * g
        ),
        restart_gpu_minutes=minutes("restart") * g,
        lost_gpu_minutes=minutes("lost") * g,
        writing_gpu_minutes=minutes("write") * g,
        open_gpu_minutes=minutes("open") * g,
        saved_share=round(d["saved_minutes"] / DAY_MINUTES, 4),
        intro=_INTRO,
        verdict=verdict,
        exit_saves=d["exit_saves"],
        min_runtime_caption=min_caption,
        grace_caption=grace_caption,
        guarantee=_GUARANTEE,
        segments=strip,
        sweep=sweep(q),
    )
