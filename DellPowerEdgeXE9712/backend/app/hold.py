"""Hold the rack or run the survivors (DCI-374). Pure arithmetic.

The coolant-fault scenario holds every GPU off while one tray's branch is
repaired. That is this twin's site policy, not an interlock. This module
prices the policy against the other choice: bring up the other 17 trays, run
a job on them, and move the job back to all 72 GPUs when the tray returns.

With ``G`` GPUs in the rack, ``T`` hours of repair wait, ``g`` GPUs the
survivors' job uses and ``R`` hours to move the job back onto all 72
(checkpoint, re-form the 72-GPU domain, restart):

    hold           loses  G * T
    run survivors  loses  (G - g) * T  +  G * R
    running wins when     R < (g / G) * T

Work lost since the last checkpoint is the same under both choices and
cancels. A job that needs the whole domain cannot run on the survivors at
all, so for it the only choice is to hold.

Where the numbers come from:

* ``T``: the delay the scenario's first fault adds, read here from the two
  traces (the faulted bring-up's ``ready`` step against the nominal one).
  Illustrative, like every time in the trace.
* ``G`` and the 68 survivors: 18 trays of four GPUs, one tray out.
* ``g`` = 64 and ``R`` = 15 minutes are this twin's assumptions. The restart
  time depends on checkpoint size and storage, which the twin does not model.
* That a partition of chosen GPUs can be formed at all: NVIDIA's
  NMX-Controller gRPC API has CreatePartition, taking a list of GPU UIDs or
  GPU locations. It gives no time for doing so.

Counted: GPU-hours of idle silicon. Not counted: the risk of a second fault
during the move, and anything a job loses by running smaller.
"""

from __future__ import annotations

from .engine import simulate
from .leveling import L
from .models import HoldResponse, HoldRow, SourceLink

GPUS_PER_TRAY = 4
TRAYS_IN_RACK = 18
GPUS = GPUS_PER_TRAY * TRAYS_IN_RACK
SURVIVOR_GPUS = GPUS - GPUS_PER_TRAY


def _repair_wait_s() -> int:
    """How much later the faulted bring-up is ready than the nominal one."""
    ready = lambda scenario: next(  # noqa: E731
        s.elapsed_seconds for s in simulate(scenario) if s.phase == "ready"
    )
    return ready("coolant-fault") - ready("nominal")


REPAIR_WAIT_S = _repair_wait_s()
#: Assumptions, shown beside every result.
DEFAULT_JOB_GPUS = 64
DEFAULT_RESTART_MIN = 15
#: What the panel offers without asking again.
GRID_JOB_GPUS = (64, 68)
GRID_RESTART_MIN = tuple(range(0, 121, 5))


def hold_cost(gpus: int, wait_h: float) -> float:
    """GPU-hours idle while the whole rack waits."""
    return gpus * wait_h


def survivor_cost(gpus: int, job_gpus: int, wait_h: float, restart_h: float) -> float:
    """GPU-hours idle when a ``job_gpus`` job runs through the wait and the
    whole rack then stops for ``restart_h`` while the job moves back."""
    return (gpus - job_gpus) * wait_h + gpus * restart_h


def breakeven_restart(job_gpus: int, gpus: int, wait_h: float) -> float:
    """The restart time, in hours, at which the two choices cost the same."""
    return job_gpus / gpus * wait_h


def breakeven_wait(job_gpus: int, gpus: int, restart_h: float) -> float | None:
    """The wait, in hours, above which a restart of ``restart_h`` pays."""
    return None if job_gpus <= 0 else restart_h * gpus / job_gpus


def row(job_gpus: int, restart_min: float, *, wait_s: float = REPAIR_WAIT_S,
        gpus: int = GPUS) -> HoldRow:
    wait_h = wait_s / 3600.0
    restart_h = restart_min / 60.0
    hold = hold_cost(gpus, wait_h)
    waiting = (gpus - job_gpus) * wait_h
    moving = gpus * restart_h
    survivors = survivor_cost(gpus, job_gpus, wait_h, restart_h)
    saving = hold - survivors
    # Compare in the closed form, so "even" is exact where the inputs are.
    edge = restart_min * 60.0 * gpus - job_gpus * wait_s
    verdict = "even" if abs(edge) < 1e-9 else "run-survivors" if edge < 0 else "hold"
    return HoldRow(
        job_gpus=job_gpus,
        restart_minutes=restart_min,
        waiting_gpu_hours=round(waiting, 1),
        moving_gpu_hours=round(moving, 1),
        survivors_gpu_hours=round(survivors, 1),
        saving_gpu_hours=round(saving, 1),
        verdict=verdict,
    )


INTRO = L(
    standard=(
        "While tray 3 waits for its branch repair, this twin's site holds "
        "all 72 GPUs off. The other choice is to bring up the 17 good trays, "
        "run a job on them, and move it back to 72 when the tray returns. "
        "Holding idles every GPU for the whole wait. Running the survivors "
        "idles only the GPUs the job cannot use, then the whole rack while "
        "the job moves back. Running wins when the move back is shorter than "
        "the wait times the share of the rack the job used. The job size and "
        "the move-back time are assumptions you can change; the twin does "
        "not simulate forming the smaller partition."
    ),
    novice=(
        "One of the rack's 18 trays is out for repair, and it takes about an "
        "hour and a half. The site in this model keeps the whole rack "
        "switched off until the tray is back, so all 72 graphics chips "
        "(GPUs) do nothing for that time. There is another way: start the 17 "
        "good trays, run a smaller job on them, and when the repaired tray "
        "returns, stop that job and start it again on the full rack. "
        "Stopping and restarting also wastes time, and it stops every chip, "
        "not just the four in the repaired tray. So the question is which "
        "wastes less: waiting with everything off, or working on most of "
        "the rack and then paying for the restart. This panel adds both up "
        "in GPU-hours, where one GPU-hour is one chip idle for one hour. "
        "The job size and the restart time are guesses you can change."
    ),
    plain=(
        "One tray is out for a repair that takes about 92 minutes. This "
        "model's site keeps all 72 GPUs off until it is back. The other "
        "option is to start the 17 good trays, run a job on them, and move "
        "the job back to the full rack afterwards. Holding wastes every GPU "
        "for the whole wait. Running on the good trays wastes only the GPUs "
        "the job leaves unused, plus the whole rack for as long as moving "
        "the job back takes. The panel adds up both in GPU-hours and shows "
        "the restart time at which they are equal. The job size and restart "
        "time are assumptions, not measurements."
    ),
    technical=(
        "Hold: G x T idle GPU-hours. Run the survivors: (G - g) x T while "
        "waiting, plus G x R to checkpoint, re-form the 72-GPU NVLink domain "
        "and restart. Running wins when R < (g / G) x T. T is the scenario's "
        "repair delay; g and R are stated assumptions. Lost work since the "
        "last checkpoint is common to both and cancels. Partitioning is a "
        "fabric-manager function this twin does not simulate."
    ),
    expert=(
        "Hold G*T vs survivors (G-g)*T + G*R; break-even R = (g/G)*T. T from "
        "the trace; g, R assumed. Partition re-form not simulated."
    ),
)

WHOLE_DOMAIN = L(
    standard=(
        "A job sharded across all 72 GPUs cannot run on 68, so the "
        "survivors have nothing to run and holding is the only choice. This "
        "is the kind of job the rack's single NVLink domain exists for."
    ),
    novice=(
        "Some jobs are split into exactly 72 pieces, one for each graphics "
        "chip, and every piece needs all the others. A job like that cannot "
        "start with four chips missing. For it there is nothing to decide: "
        "the rack has to wait for the repair. Running one job across all 72 "
        "chips at once is what this rack was built to do."
    ),
    plain=(
        "A job that is spread across all 72 GPUs cannot start on 68. The 17 "
        "good trays would have nothing to run, so the rack waits either "
        "way. Jobs of this kind are the reason the rack joins all 72 GPUs "
        "into one group."
    ),
    technical=(
        "A job sharded across the full 72-GPU domain has g = 0 on the "
        "survivors: the run-survivors option does not exist and the hold is "
        "forced. This is the workload the single NVLink domain is for."
    ),
    expert="Whole-domain job: g = 0, no survivors' option; hold is forced.",
)

ASSUMPTIONS = [
    "Estimates. The repair wait is the delay this twin's coolant-fault trace "
    "adds; it and every other time in the trace are illustrative.",
    "The job size (64 GPUs, a power of two that fits in the 68 survivors) "
    "and the 15-minute move back are assumptions. The move depends on "
    "checkpoint size and storage, which this twin does not model.",
    "Counted: idle GPU-hours. Not counted: a second fault during the move, "
    "and what a job loses by running smaller.",
    "The same sum applies to the scenario's second fault, the leak under "
    "load, with the service wait in place of the repair wait. This twin "
    "states no service wait, so no figure is given for it.",
]

SOURCES = [
    SourceLink(
        label=(
            "NVIDIA NMX-Controller gRPC API (v1.1.0): CreatePartition takes a "
            "list of GPU UIDs or GPU locations; partitions can be updated and "
            "deleted. No time for forming one is given"
        ),
        url="https://networking-docs.nvidia.com/nmxcswum/11/grpc-api",
    ),
]


def hold(
    *,
    restart_min: float = DEFAULT_RESTART_MIN,
    job_gpus: int = DEFAULT_JOB_GPUS,
    whole_domain: bool = False,
    wait_min: float | None = None,
) -> HoldResponse:
    """The ledger for one set of inputs, plus every job size and restart time
    the panel offers (so a static build answers the panel from one file)."""
    wait_s = REPAIR_WAIT_S if wait_min is None else wait_min * 60.0
    wait_h = wait_s / 3600.0
    chosen = None if whole_domain else row(job_gpus, restart_min, wait_s=wait_s)
    even_wait = breakeven_wait(job_gpus, GPUS, restart_min / 60.0)
    return HoldResponse(
        gpus=GPUS,
        survivor_gpus=SURVIVOR_GPUS,
        job_gpus=job_gpus,
        whole_domain=whole_domain,
        wait_seconds=round(wait_s, 3),
        wait_minutes=round(wait_s / 60.0, 1),
        restart_minutes=restart_min,
        hold_gpu_hours=round(hold_cost(GPUS, wait_h), 1),
        result=chosen,
        verdict="hold" if chosen is None else chosen.verdict,
        breakeven_restart_minutes=(
            None if whole_domain
            else round(breakeven_restart(job_gpus, GPUS, wait_h) * 60.0, 1)
        ),
        breakeven_wait_minutes=(
            None if whole_domain or even_wait is None else round(even_wait * 60.0, 1)
        ),
        grid=[row(g, r, wait_s=wait_s) for g in GRID_JOB_GPUS for r in GRID_RESTART_MIN],
        intro=INTRO,
        whole_domain_reason=WHOLE_DOMAIN,
        assumptions=ASSUMPTIONS,
        sources=SOURCES,
    )
