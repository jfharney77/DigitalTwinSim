"""Pure scheduling engine for the NVIDIA Run:ai twin.

``simulate()`` returns the deterministic trace of one working day on one
node pool: 32 GPUs in four servers, shared by three projects whose deserved
quotas add up to the pool. Same purity rule as every other twin in this
repo: no FastAPI, no IO, no timers, no randomness. The frontend owns the
playback clock and each ``ScheduleState`` is plain data.

The one idea is that a quota is a guarantee and not a fence, so the engine
is one small scheduler (``run``) that takes a policy:

* ``reclaim`` is the behaviour NVIDIA documents for Run:ai. Workloads inside
  a project's deserved quota are allocated first. Preemptible workloads may
  then run over quota on GPUs nobody is using. When a project asks for GPUs
  inside its own quota and none are idle, the scheduler reclaims them from
  projects running over quota: the borrower's workload is evicted and goes
  back to pending.
* ``static`` is the fence: each project may use its own quota and no more.
* ``noreclaim`` is the free-for-all: borrowing as above, and nothing is ever
  taken back.

All three run the same demand. The trace is the ``reclaim`` run; the other
two ride beside it as counterfactuals, so the two hero counters are measured
and not asserted: ``gpusIdleWhileJobsWait`` is 0 under ``reclaim`` and above
0 under ``static``; ``guaranteesViolated`` is 0 under ``reclaim`` and above
0 under ``noreclaim``.

Every counter is recomputed from three tables on each step (one row per GPU,
per workload, per project). Two ledgers hold exactly, with no tolerance:

    allocated + idle == pool                      (GPUs, every step)
    allocated == within quota + over quota        (per project, every step)
    sum(over quota) + idle == sum(unused quota)   (because quotas sum to the pool)
    allocated + idle == pool x elapsed            (GPU-minutes, cumulative)
    allocated == useful + lost + terminating      (GPU-minutes, cumulative)

``run(..., checkpointing=...)`` is the same day with one thing changed
(DCI-104): a checkpoint write takes time, and each training workload sets its
interval from how often it is interrupted in its current state. The ledger
then has a fourth term, ``+ checkpointing``. ``simulate()`` never passes it,
so the default trace is byte for byte what it was; ``app/checkpoint_day.py``
builds the other one.

What is sourced and what is this twin's reading (see README.md): the rules
(in-quota before over quota, only preemptible workloads over quota, reclaim
between projects, eviction back to pending, gang scheduling, the default
priorities 40 / 125 / 150) are from NVIDIA's Run:ai documentation. The pool,
the projects, the workloads, every time of day, the checkpoint intervals,
and the one-minute eviction are illustrative. The order in which reclaim
picks its victim (the project furthest over quota, then lowest priority,
then most recently started) is a simplification of KAI Scheduler's, read
from its source: queues above fair share in reverse scheduling order (at
equal queue priority, the largest allocated-to-fair-share ratio first),
then the lowest workload priority, then the most recently created. Both
give the same victim on this day.
"""

from __future__ import annotations

from .checkpointing import optimal_interval, whole_minutes
from .leveling import L
from .models import (
    GpuSlot,
    JobInfo,
    JobState,
    PolicyCounters,
    PolicyInfo,
    PoolInfo,
    ProjectInfo,
    ProjectState,
    ScheduleState,
)

# --- the constants -----------------------------------------------------------

PHASES = ("quotas", "inquota", "borrow", "return", "reclaim", "resume", "steady")

NODES = 4
GPUS_PER_NODE = 8
POOL_GPUS = NODES * GPUS_PER_NODE

#: project id -> (display name, deserved quota in GPUs). They sum to the pool.
PROJECTS: dict[str, tuple[str, int]] = {
    "vision": ("Vision", 12),
    "nlp": ("NLP", 12),
    "robotics": ("Robotics", 8),
}
QUOTAS: dict[str, int] = {p: q for p, (_, q) in PROJECTS.items()}

#: NVIDIA's documented default priority per workload category, and the rule
#: that a priority of 100 or more is non-preemptible.
CATEGORY_PRIORITY = {"train": 40, "build": 125, "deploy": 150}
NON_PREEMPTIBLE_FROM = 100

#: The day starts at 07:00 (illustrative).
DAY_START_MINUTES = 7 * 60

#: Minutes from the day's start at which the engine takes a step. A workload
#: is submitted on a tick; the scheduler runs one cycle on every tick.
TICKS = (0, 60, 120, 180, 240, 430, 431, 660, 780)

#: Illustrative: minutes between a workload being told to stop and its GPUs
#: being free. NVIDIA documents a 30-second default to save on exit,
#: configurable up to 5 minutes; this twin rounds the eviction to one minute.
EVICTION_MINUTES = 1

#: Lost GPU-minutes per UI dwell tick on the eviction step.
LOST_GPU_MINUTES_PER_TICK = 25

#: The day's demand: (id, name, project, category, GPUs, submitted at minute,
#: minutes of work or None for a service, minutes between checkpoints).
_DEMAND = (
    ("v-serve", "Vision inference service", "vision", "deploy", 4, 60, None, None),
    ("n-notebooks", "NLP notebooks", "nlp", "build", 2, 60, None, None),
    ("r-sim", "Robotics simulation training", "robotics", "train", 4, 60, 900, 60),
    ("v-train", "Vision distributed training", "vision", "train", 8, 120, 540, 60),
    ("v-sweep", "Vision hyperparameter sweep", "vision", "train", 8, 180, 900, 45),
    ("r-policy", "Robotics policy training", "robotics", "train", 4, 240, 900, 60),
    ("r-explore", "Robotics exploration run", "robotics", "train", 2, 240, 540, 60),
    ("n-finetune", "NLP fine-tuning", "nlp", "train", 8, 430, 900, 60),
)

POLICIES = ("reclaim", "static", "noreclaim")

CONTROL = "control-plane"
SCHEDULER = "kai-scheduler"
DEPARTMENT = "dept-research"
POOL = "node-pool"
STORAGE = "checkpoint-store"


def clock(minutes: int) -> str:
    """Minutes since the start of the trace as a wall-clock string."""
    total = DAY_START_MINUTES + minutes
    return f"{total // 60:02d}:{total % 60:02d}"


POOL_INFO = PoolInfo(
    name="One node pool, one department, three projects",
    pool_gpus=POOL_GPUS,
    nodes=NODES,
    gpus_per_node=GPUS_PER_NODE,
    projects=[ProjectInfo(id=p, name=n, quota=q) for p, (n, q) in PROJECTS.items()],
    jobs=[
        JobInfo(
            id=i, name=n, project=p, category=c, gpus=g,
            priority=CATEGORY_PRIORITY[c],
            preemptible=CATEGORY_PRIORITY[c] < NON_PREEMPTIBLE_FROM,
            submit_clock=clock(t), work_minutes=w, checkpoint_interval_minutes=k,
        )
        for i, n, p, c, g, t, w, k in _DEMAND
    ],
    policies=[
        PolicyInfo(
            id="reclaim", name="Run:ai: quota with borrowing and reclaim",
            summary=(
                "In-quota workloads first, preemptible workloads over quota "
                "on idle GPUs, and reclaim when an owner asks for its quota."
            ),
        ),
        PolicyInfo(
            id="static", name="Static partition: the fence",
            summary="Each project may use its own quota and nothing more.",
        ),
        PolicyInfo(
            id="noreclaim", name="Borrowing with no reclaim: the free-for-all",
            summary="Idle GPUs are lent, and nothing is ever taken back.",
        ),
    ],
)


# --- the scheduler -----------------------------------------------------------


def priority_of(job_id: str, category: str, priorities: dict[str, int] | None = None) -> int:
    """A workload's priority: its category's documented default, unless the
    submitter set one (the failure scenario does, for one workload)."""
    return (priorities or {}).get(job_id, CATEGORY_PRIORITY[category])


def _new_jobs(
    priorities: dict[str, int] | None = None, demand: tuple | None = None
) -> list[dict]:
    return [
        dict(
            id=i, name=n, project=p, category=c, gpus=g,
            priority=priority_of(i, c, priorities),
            preemptible=priority_of(i, c, priorities) < NON_PREEMPTIBLE_FROM,
            submit=t, work=w, interval=k, order=order,
            status="unsubmitted", progress=0, lost=0, evictions=0, waited=0,
            started=None, slots=[], entitled=False,
        )
        for order, (i, n, p, c, g, t, w, k) in enumerate(demand or _DEMAND)
    ]


def checkpointed(progress: int, interval: int | None) -> int:
    """Minutes of work saved by periodic checkpoints. A service holds no
    training state, so all of its minutes count."""
    if interval is None:
        return progress
    return (progress // interval) * interval


def _saved(job: dict) -> int:
    """Minutes of work a workload's checkpoints hold. With fixed intervals
    that is a whole number of intervals. Under ``checkpointing`` a training
    workload tracks its own last completed write."""
    if "saved" in job and job["work"] is not None:
        return job["saved"]
    return checkpointed(job["progress"], job["interval"])


def _advance(job: dict, minutes: int, delta: int) -> None:
    """A training workload's minutes on its GPUs when a write takes ``delta``
    of them: work until a checkpoint is due, then write. A write is due after
    ``interval`` minutes of unsaved work, and never once the work is done.
    The progress is saved only when the write completes."""
    for _ in range(minutes):
        due = (
            job["periodic"]
            and job["progress"] - job["saved"] >= job["interval"]
            and job["progress"] < job["work"]
        )
        if job["writing"] or due:
            job["writing"] += 1
            job["write_minutes"] += 1
            if job["writing"] == delta:
                job["saved"] = job["progress"]
                job["writing"] = 0
                job["writes"] += 1
        else:
            job["progress"] += 1


def interrupt_mean_minutes(quota_state: str, gpus: int, checkpointing: dict) -> float:
    """Mean minutes between interruptions: a reclaim while borrowing, a
    hardware fault on any one of the workload's GPUs inside quota."""
    if quota_state == "borrowing":
        return float(checkpointing["borrow_mean"])
    return checkpointing["gpu_mtbf_hours"] * 60.0 / gpus


def _retune(jobs: list[dict], quotas: dict[str, int], checkpointing: dict) -> None:
    """Set each training workload's interval for the state it is in now. It
    is recomputed only when the workload starts or crosses its quota line,
    and capped at the work it has left: an interval that reaches the end
    means nothing is written before the workload finishes."""
    over = over_quota_gpus(jobs, quotas)
    for j in jobs:
        if j["work"] is None:
            continue
        if j["status"] == "terminating":
            continue  # told to stop: it keeps the settings it was running with
        if j["status"] != "running":
            j.update(quota_state=None, mean=None, interval=None, periodic=False, writing=0)
            continue
        state = "borrowing" if over[j["id"]] > 0 else "inquota"
        if state == j["quota_state"]:
            continue
        mean = interrupt_mean_minutes(state, j["gpus"], checkpointing)
        tau = whole_minutes(optimal_interval(checkpointing["delta"], mean))
        remaining = j["work"] - j["progress"]
        j.update(
            quota_state=state, mean=mean,
            interval=min(tau, remaining), periodic=tau < remaining,
        )


def _holding(jobs: list[dict]) -> list[dict]:
    return [j for j in jobs if j["status"] in ("running", "terminating")]


def _allocated(jobs: list[dict], project: str | None = None) -> int:
    return sum(
        j["gpus"] for j in _holding(jobs)
        if project is None or j["project"] == project
    )


def _quota_order(jobs: list[dict], project: str) -> list[dict]:
    """The order in which a project's running workloads fill its quota:
    non-preemptible first, then by priority, then oldest first. Whatever
    falls past the quota is over quota."""
    mine = [j for j in _holding(jobs) if j["project"] == project]
    return sorted(mine, key=lambda j: (j["preemptible"], -j["priority"], j["started"], j["order"]))


def over_quota_gpus(jobs: list[dict], quotas: dict[str, int] | None = None) -> dict[str, int]:
    """Job id -> how many of its GPUs are beyond its project's quota."""
    out: dict[str, int] = {}
    for project, quota in (quotas or QUOTAS).items():
        used = 0
        for j in _quota_order(jobs, project):
            inside = max(0, min(j["gpus"], quota - used))
            out[j["id"]] = j["gpus"] - inside
            used += j["gpus"]
    return out


def _is_entitled(jobs: list[dict], job: dict, quotas: dict[str, int] | None = None) -> bool:
    """A pending workload is entitled when it fits inside what is left of its
    project's deserved quota."""
    return _allocated(jobs, job["project"]) + job["gpus"] <= (quotas or QUOTAS)[job["project"]]


def idle_while_jobs_wait(idle: int, pending_gpus: list[int]) -> int:
    """GPUs that are idle while a waiting workload would fit on them. A
    workload is a gang: it counts only if all of its GPUs fit."""
    free, count = idle, 0
    for g in pending_gpus:
        if g <= free:
            free -= g
            count += g
    return count


def _pending(jobs: list[dict]) -> list[dict]:
    waiting = [j for j in jobs if j["status"] == "pending"]
    return sorted(waiting, key=lambda j: (-j["priority"], j["submit"], j["order"]))


def _free_slots(jobs: list[dict], pool_gpus: int = POOL_GPUS) -> list[int]:
    taken = {s for j in _holding(jobs) for s in j["slots"]}
    return [i for i in range(pool_gpus) if i not in taken]


def _start(
    jobs: list[dict], job: dict, now: int, pool_gpus: int = POOL_GPUS,
    placement: str = "flat",
) -> None:
    """Bind every GPU of the gang at once. ``flat`` (the day as served) packs
    from the first free GPU, whatever server it is in; ``node`` places by
    best fit over servers (``node_slots``)."""
    if placement == "node":
        job["slots"] = node_slots(_free_slots(jobs, pool_gpus), job["gpus"])
    else:
        free = _free_slots(jobs, pool_gpus)
        job["slots"] = free[: job["gpus"]]
    job["status"] = "running"
    job["started"] = now
    job["entitled"] = False


# --- placement by server (DCI-103) -------------------------------------------
#
# ``flat`` is the scheduler the day has always used: the pool is one row of
# 32 GPUs and a gang takes the first free ones, across a server edge if that
# is where they are. ``node`` is the opt-in alternative: best fit over the
# four servers. A workload of at most one server's GPUs never crosses a
# server edge; a gang of a whole server or more takes whole empty servers.
# This is the twin's placement rule, a mental model and not KAI Scheduler's
# algorithm (KAI has its own bin-packing and topology options).

PLACEMENTS = ("flat", "node")


def node_of(slot: int) -> int:
    """The server (1 to ``NODES``) a GPU index is in, as the map numbers it."""
    return slot // GPUS_PER_NODE + 1


def nodes_of(slots: list[int]) -> list[int]:
    return sorted({node_of(s) for s in slots})


def _free_by_node(free: list[int]) -> dict[int, list[int]]:
    out: dict[int, list[int]] = {}
    for s in sorted(free):
        out.setdefault(node_of(s), []).append(s)
    return out


def node_slots(free: list[int], gpus: int) -> list[int] | None:
    """Best fit over servers, or ``None`` when no placement exists.

    A workload of fewer GPUs than a server goes to the server with the fewest
    free GPUs that still holds it (ties to the lowest server), on that
    server's lowest free GPUs. A gang of a server or more needs
    ``ceil(gpus / GPUS_PER_NODE)`` empty servers, the lowest first."""
    by_node = _free_by_node(free)
    if gpus < GPUS_PER_NODE:
        fits = [n for n, s in by_node.items() if len(s) >= gpus]
        if not fits:
            return None
        best = min(fits, key=lambda n: (len(by_node[n]), n))
        return by_node[best][:gpus]
    whole = -(-gpus // GPUS_PER_NODE)
    empty = sorted(n for n, s in by_node.items() if len(s) == GPUS_PER_NODE)
    if len(empty) < whole:
        return None
    return [s for n in empty[:whole] for s in by_node[n]][:gpus]


def _fits(jobs: list[dict], gpus: int, pool_gpus: int, placement: str) -> bool:
    if placement == "node":
        return node_slots(_free_slots(jobs, pool_gpus), gpus) is not None
    return len(_free_slots(jobs, pool_gpus)) >= gpus


def straddles(slots: list[int]) -> bool:
    """True when a workload's GPUs are in more than one server."""
    return len(nodes_of(slots)) > 1


def remaining_minutes(job: dict) -> int:
    return job["work"] - job["progress"]


def consolidation_plan(
    jobs: list[dict], gang: dict, pool_gpus: int, restart_minutes: int
) -> dict | None:
    """Section 4 of ``spec_topology.md``, with the day's exact remaining work.

    When a whole-server gang waits, at least that many GPUs are idle and no
    server is empty, empty the busy server with the fewest busy GPUs by moving
    its workloads, by best fit, onto the other servers' idle GPUs. Only
    running preemptible training workloads move. Returns the plan with its
    price, or ``None`` when no server can be emptied:

        cost    = sum(gpus x (minutes since last checkpoint + restart))
        benefit = gang GPUs x the longest remaining work on that server
        move    iff benefit > cost
    """
    free = _free_slots(jobs, pool_gpus)
    if len(free) < gang["gpus"] or node_slots(free, gang["gpus"]) is not None:
        return None
    busy: dict[int, list[dict]] = {}
    for j in _holding(jobs):
        for n in nodes_of(j["slots"]):
            busy.setdefault(n, []).append(j)
    order = sorted(
        busy, key=lambda n: (sum(1 for j in _holding(jobs) for s in j["slots"] if node_of(s) == n), n)
    )
    for n in order:
        movers = busy[n]
        if any(
            j["status"] != "running" or not j["preemptible"] or j["work"] is None
            or straddles(j["slots"])
            for j in movers
        ):
            continue
        # Re-place the movers, largest first, on the other servers' idle GPUs.
        pool = [s for s in free if node_of(s) != n]
        moves: dict[str, list[int]] = {}
        for j in sorted(movers, key=lambda j: (-j["gpus"], j["order"])):
            slots = node_slots(pool, j["gpus"])
            if slots is None:
                moves = {}
                break
            moves[j["id"]] = slots
            pool = [s for s in pool if s not in slots]
        if not moves:
            continue
        cost = sum(
            j["gpus"] * ((j["progress"] - _saved(j)) + restart_minutes) for j in movers
        )
        benefit = gang["gpus"] * max(remaining_minutes(j) for j in movers)
        return dict(
            node=n, moves=moves, cost=cost, benefit=benefit, move=benefit > cost,
            movers=[j["id"] for j in movers],
        )
    return None


def _consolidate(jobs: list[dict], plan: dict, restart_minutes: int) -> None:
    """Carry out a plan: each moved workload loses its work since its last
    checkpoint now and spends ``restart_minutes`` on its new GPUs before it
    works again; both are booked to ``lost`` as the time passes."""
    for j in jobs:
        if j["id"] in plan["moves"]:
            kept = _saved(j)
            loss = (j["progress"] - kept) * j["gpus"]
            j["lost"] += loss
            j["moved_lost"] = j.get("moved_lost", 0) + loss
            j["progress"] = kept
            j["slots"] = plan["moves"][j["id"]]
            j["restart"] = restart_minutes
            j["moves"] = j.get("moves", 0) + 1


def _pick_victims(
    jobs: list[dict], need: int, owner: str, quotas: dict[str, int] | None = None
) -> list[dict]:
    """Reclaim: take back over-quota GPUs from other projects until ``need``
    is covered. Whole workloads are evicted, since a gang cannot run on part
    of its GPUs. Order: the project furthest over its quota, then lowest
    priority, then most recently started. That simplifies KAI Scheduler's
    order (largest allocated-to-fair-share ratio, then lowest priority, then
    most recently created; pkg/scheduler/framework/session_plugins.go and
    plugins/proportion/queue_order) and picks the same victim in the trace."""
    quotas = quotas or QUOTAS
    over = over_quota_gpus(jobs, quotas)
    by_project = {
        p: sum(over[j["id"]] for j in _holding(jobs) if j["project"] == p)
        for p in quotas
    }
    candidates = [
        j for j in jobs
        if j["status"] == "running" and j["preemptible"]
        and j["project"] != owner and over[j["id"]] > 0
    ]
    candidates.sort(key=lambda j: (-by_project[j["project"]], j["priority"], -j["started"], -j["order"]))
    victims, freed = [], 0
    for j in candidates:
        if freed >= need:
            break
        victims.append(j)
        freed += j["gpus"]
    return victims if freed >= need else []


def _cycle(
    jobs: list[dict], policy: str, now: int,
    pool_gpus: int = POOL_GPUS, quotas: dict[str, int] | None = None,
    placement: str = "flat", consolidation: dict | None = None,
    log: list[dict] | None = None,
) -> list[str]:
    """One scheduling cycle. Returns the ids of workloads it touched.

    ``placement`` and ``consolidation`` are opt-in (DCI-103); with the
    defaults every branch below is the one the day has always taken."""
    quotas = quotas or QUOTAS
    touched: list[str] = []
    # A workload told to stop on the previous tick is gone now. It keeps what
    # its last checkpoint saved and returns to its project's queue.
    for j in jobs:
        if j["status"] == "terminating":
            kept = _saved(j)
            j["lost"] += (j["progress"] - kept) * j["gpus"]
            j["progress"] = kept
            j["evictions"] += 1
            j["status"] = "pending"
            j["slots"] = []
            touched.append(j["id"])
    # 1. In-quota requests are allocated before anything else.
    for j in _pending(jobs):
        if _is_entitled(jobs, j, quotas) and _fits(jobs, j["gpus"], pool_gpus, placement):
            _start(jobs, j, now, pool_gpus, placement)
            touched.append(j["id"])
    # 1b. Consolidation (opt-in, node placement only): an in-quota gang of a
    # whole server that the idle count covers and no server can hold.
    if placement == "node" and consolidation:
        restart = consolidation["restart_minutes"]
        for j in _pending(jobs):
            if j["gpus"] != GPUS_PER_NODE or not _is_entitled(jobs, j, quotas):
                continue
            plan = consolidation_plan(jobs, j, pool_gpus, restart)
            if plan is None:
                continue
            if log is not None:
                log.append(dict(plan, gang=j["id"], now=now))
            if plan["move"]:
                _consolidate(jobs, plan, restart)
                _start(jobs, j, now, pool_gpus, placement)
                touched.extend([*plan["movers"], j["id"]])
    # 2. Reclaim: an in-quota request with no idle GPUs to run on.
    if policy == "reclaim" and placement == "node":
        for j in _pending(jobs):
            if not _is_entitled(jobs, j, quotas):
                continue
            for victim in _node_victims(jobs, j, quotas, pool_gpus):
                victim["status"] = "terminating"
                touched.extend([victim["id"], j["id"]])
    elif policy == "reclaim":
        for j in _pending(jobs):
            if not _is_entitled(jobs, j, quotas):
                continue
            already = sum(v["gpus"] for v in jobs if v["status"] == "terminating")
            need = j["gpus"] - len(_free_slots(jobs, pool_gpus)) - already
            for victim in _pick_victims(jobs, need, j["project"], quotas) if need > 0 else []:
                victim["status"] = "terminating"
                touched.extend([victim["id"], j["id"]])
    # 3. Over quota: preemptible workloads on GPUs nobody is using.
    if policy != "static":
        reserved = sum(j["gpus"] for j in _pending(jobs) if _is_entitled(jobs, j, quotas))
        for j in _pending(jobs):
            if _is_entitled(jobs, j, quotas) or not j["preemptible"]:
                continue
            if policy == "reclaim" and reserved:
                continue  # idle GPUs are spoken for by an in-quota request
            if _fits(jobs, j["gpus"], pool_gpus, placement):
                _start(jobs, j, now, pool_gpus, placement)
                touched.append(j["id"])
    for j in jobs:
        j["entitled"] = j["status"] == "pending" and _is_entitled(jobs, j, quotas)
    return touched


def _node_victims(
    jobs: list[dict], job: dict, quotas: dict[str, int], pool_gpus: int
) -> list[dict]:
    """Reclaim under node placement. KAI Scheduler adds victims in its order
    until a simulation places the whole pending workload; here the order is
    the twin's (``_pick_victims``) and the simulation is ``node_slots`` on the
    idle GPUs plus those of workloads already told to stop. Nothing is
    evicted when no set of candidates makes room."""
    incoming = _free_slots(jobs, pool_gpus) + [
        s for v in jobs if v["status"] == "terminating" for s in v["slots"]
    ]
    if node_slots(incoming, job["gpus"]) is not None:
        return []
    over = over_quota_gpus(jobs, quotas)
    by_project = {
        p: sum(over[j["id"]] for j in _holding(jobs) if j["project"] == p)
        for p in quotas
    }
    candidates = sorted(
        (
            j for j in jobs
            if j["status"] == "running" and j["preemptible"]
            and j["project"] != job["project"] and over[j["id"]] > 0
        ),
        key=lambda j: (-by_project[j["project"]], j["priority"], -j["started"], -j["order"]),
    )
    victims: list[dict] = []
    for v in candidates:
        victims.append(v)
        if node_slots(incoming + [s for w in victims for s in w["slots"]], job["gpus"]) is not None:
            return victims
    return []


def placement_exists(jobs: list[dict], gpus: int, extra: list[int] | None = None) -> bool:
    return node_slots(_free_slots(jobs) + (extra or []), gpus) is not None


def idle_while_jobs_wait_node(jobs: list[dict]) -> int:
    """The hero counter when placement is by server: a waiting gang counts
    only if a placement exists for it on the idle GPUs, not if the count
    covers it. Gangs are taken in queue order and each placement uses up its
    GPUs."""
    free, count = _free_slots(jobs), 0
    for j in _pending(jobs):
        slots = node_slots(free, j["gpus"])
        if slots is not None:
            free = [s for s in free if s not in slots]
            count += j["gpus"]
    return count


def gpus_stranded_for_gangs(jobs: list[dict]) -> int:
    """Idle GPUs while a whole-server gang waits, the idle count covers it
    and no server is empty: capacity that exists and cannot be used."""
    free = _free_slots(jobs)
    stranded = any(
        j["gpus"] >= GPUS_PER_NODE and len(free) >= j["gpus"]
        and node_slots(free, j["gpus"]) is None
        for j in _pending(jobs)
    )
    return len(free) if stranded else 0


def guarantees_violated_node(jobs: list[dict]) -> int:
    """``guarantees_violated`` under node placement: a pending in-quota
    request with no placement on the idle GPUs plus those already on their
    way back from an eviction."""
    incoming = [s for j in jobs if j["status"] == "terminating" for s in j["slots"]]
    broken = {
        j["project"] for j in jobs
        if j["status"] == "pending" and _is_entitled(jobs, j)
        and not placement_exists(jobs, j["gpus"], incoming)
    }
    return len(broken)


def guarantees_violated(jobs: list[dict]) -> int:
    """Projects with a pending in-quota request that nothing is being freed
    for: the request is larger than the idle GPUs plus the GPUs already on
    their way back from an eviction."""
    incoming = len(_free_slots(jobs)) + sum(
        j["gpus"] for j in jobs if j["status"] == "terminating"
    )
    broken = {
        j["project"] for j in jobs
        if j["status"] == "pending" and _is_entitled(jobs, j) and j["gpus"] > incoming
    }
    return len(broken)


def run(
    policy: str, pool_gpus: int = POOL_GPUS, quotas: dict[str, int] | None = None,
    *, priorities: dict[str, int] | None = None, ticks: tuple[int, ...] = TICKS,
    checkpointing: dict | None = None,
    placement: str = "flat", consolidation: dict | None = None,
    demand: tuple | None = None,
) -> list[dict]:
    """The day's demand under one policy: one snapshot per tick.

    ``placement``, ``consolidation`` and ``demand`` are opt-in (DCI-103,
    ``app/topology_day.py``): ``placement="node"`` places by best fit over
    servers, ``consolidation=dict(restart_minutes=)`` lets the scheduler move
    small workloads to give a waiting gang a whole server, and ``demand``
    replaces the day's workloads. The defaults are the day as served.

    ``pool_gpus`` and ``quotas`` default to the twin's own pool and projects,
    which is the trace ``simulate()`` serves. A caller that hands in another
    pool (the composition layer does, from a MIG partition) must hand in
    quotas for the same projects that add up to it: the ledgers in this
    module's docstring rest on quotas summing to the pool.

    ``checkpointing`` is ``None`` for the day as served: fixed intervals and
    free writes. Given ``dict(delta=, borrow_mean=, gpu_mtbf_hours=)`` (whole
    minutes per write, mean minutes between reclaims for a borrower, hours
    between failures of one GPU) a write takes ``delta`` minutes of the
    workload's own time and its interval follows its quota status
    (``_retune``)."""
    quotas = dict(quotas) if quotas is not None else QUOTAS
    if set(quotas) != set(QUOTAS) or sum(quotas.values()) != pool_gpus:
        raise ValueError(
            f"quotas {quotas} must cover the projects {sorted(QUOTAS)} and add up to "
            f"the pool of {pool_gpus}"
        )
    # ``priorities`` and ``ticks`` default to the day ``simulate()`` serves;
    # the failure scenario (``app/scenarios.py``) passes its own.
    if placement not in PLACEMENTS:
        raise ValueError(f"placement {placement!r} is not one of {PLACEMENTS}")
    jobs = _new_jobs(priorities, demand)
    if checkpointing:
        for j in jobs:
            if j["work"] is not None:
                j.update(
                    interval=None, quota_state=None, mean=None, periodic=False,
                    saved=0, writing=0, writes=0, write_minutes=0,
                )
    ledger = dict(allocated=0, idle=0, terminating=0, owner_wait=0)
    snaps: list[dict] = []
    previous = 0
    for now in ticks:
        dt = now - previous
        previous = now
        # Time passes with the statuses the last cycle left behind.
        held = _allocated(jobs)
        ledger["allocated"] += held * dt
        ledger["idle"] += (pool_gpus - held) * dt
        for j in jobs:
            if j["status"] == "running":
                if checkpointing and j["work"] is not None:
                    _advance(j, dt, checkpointing["delta"])
                elif j.get("restart"):
                    # A moved workload restarting: its GPUs are held and do
                    # no work, which is booked as lost (consolidation's R).
                    r = min(j["restart"], dt)
                    j["restart"] -= r
                    j["lost"] += r * j["gpus"]
                    j["moved_lost"] = j.get("moved_lost", 0) + r * j["gpus"]
                    j["progress"] += dt - r
                else:
                    j["progress"] += dt
            elif j["status"] == "terminating":
                ledger["terminating"] += j["gpus"] * dt
            elif j["status"] == "pending":
                j["waited"] += dt
                if j["entitled"]:
                    ledger["owner_wait"] += dt
        finished = []
        for j in jobs:
            if j["status"] == "running" and j["work"] is not None and j["progress"] >= j["work"]:
                j["status"], j["slots"] = "done", []
                finished.append(j["id"])
        submitted = []
        for j in jobs:
            if j["status"] == "unsubmitted" and j["submit"] == now:
                j["status"] = "pending"
                submitted.append(j["id"])
        moves: list[dict] = []
        if placement == "flat" and not consolidation:
            touched = _cycle(jobs, policy, now, pool_gpus, quotas)
        else:
            touched = _cycle(
                jobs, policy, now, pool_gpus, quotas, placement, consolidation, moves
            )
        if checkpointing:
            _retune(jobs, quotas, checkpointing)
        snaps.append(dict(
            now=now,
            jobs=[dict(j, slots=list(j["slots"])) for j in jobs],
            ledger=dict(ledger),
            touched=sorted({*finished, *submitted, *touched}),
            finished=finished,
            **({"consolidations": moves} if placement != "flat" or consolidation else {}),
        ))
    return snaps


def _counters(policy: str, snap: dict) -> PolicyCounters:
    jobs = snap["jobs"]
    allocated = _allocated(jobs)
    idle = POOL_GPUS - allocated
    pending = _pending(jobs)
    return PolicyCounters(
        policy=policy,
        gpus_allocated=allocated,
        gpus_idle=idle,
        jobs_pending=len(pending),
        gpus_idle_while_jobs_wait=idle_while_jobs_wait(idle, [j["gpus"] for j in pending]),
        guarantees_violated=guarantees_violated(jobs),
        owner_wait_minutes=snap["ledger"]["owner_wait"],
        evictions=sum(j["evictions"] for j in jobs),
        lost_gpu_minutes=sum(j["lost"] for j in jobs),
        useful_gpu_minutes=sum(j["gpus"] * j["progress"] for j in jobs),
        idle_gpu_minutes=snap["ledger"]["idle"],
    )


def cycle_cost_for(lost_gpu_minutes_this_step: int) -> int:
    """UI dwell: an ordinary scheduling step is one tick; a step that throws
    work away dwells one tick per 25 GPU-minutes lost."""
    return max(1, lost_gpu_minutes_this_step // LOST_GPU_MINUTES_PER_TICK)


def _node_region(slot: int) -> str:
    return f"node-{slot // GPUS_PER_NODE + 1}"


def _active(snap: dict, before: dict | None) -> list[str]:
    """Regions doing work at this step, derived from what the cycle touched."""
    jobs = {j["id"]: j for j in snap["jobs"]}
    old = {j["id"]: j for j in before["jobs"]} if before else {}
    touched = [jobs[i] for i in snap["touched"]]
    if not touched:
        return [CONTROL, DEPARTMENT, *(f"project-{p}" for p in QUOTAS)]
    regions = [SCHEDULER, POOL]
    for j in touched:
        regions.append(f"project-{j['project']}")
        slots = j["slots"] or old.get(j["id"], {}).get("slots", [])
        regions.extend(_node_region(s) for s in slots)
    for j in snap["jobs"]:
        if j["status"] == "pending":
            regions.append(f"queue-{j['project']}")
    # A checkpoint is read or relied on when a workload is told to stop, is
    # evicted, or starts again after an eviction.
    for j in touched:
        was = old.get(j["id"], {}).get("status")
        if j["status"] == "terminating" or was == "terminating" or (
            j["status"] == "running" and j["evictions"] and was == "pending"
        ):
            regions.append(STORAGE)
    return list(dict.fromkeys(regions))


def simulate() -> list[ScheduleState]:
    """One day on the pool under Run:ai's policy, with the same day under a
    static partition and under borrowing without reclaim beside it."""
    runs = {policy: run(policy) for policy in POLICIES}
    return build_trace(runs, _copy())


def build_trace(
    runs: dict[str, list[dict]],
    copy: list[tuple[str, str, str]],
    state_cls: type[ScheduleState] = ScheduleState,
    costs: list[int] | None = None,
) -> list[ScheduleState]:
    """Turn one day's snapshots into states. ``simulate()`` passes its own
    runs and prose; the failure scenario passes its own, with a state class
    that may carry a non-zero hero counter and its own dwell per step."""
    trace: list[ScheduleState] = []
    for i, snap in enumerate(runs["reclaim"]):
        jobs = snap["jobs"]
        before = runs["reclaim"][i - 1] if i else None
        over = over_quota_gpus(jobs)
        slot_owner = {s: j for j in _holding(jobs) for s in j["slots"]}
        # Mark the last ``over`` GPUs of each workload as the borrowed ones.
        borrowed_slots = {
            s for j in _holding(jobs) for s in j["slots"][j["gpus"] - over[j["id"]]:]
        }
        mine = _counters("reclaim", snap)
        lost_before = sum(j["lost"] for j in before["jobs"]) if before else 0
        phase, label, description = copy[i]
        trace.append(state_cls(
            step=i,
            phase=phase,
            label=label,
            description=description,
            active_regions=_active(snap, before),
            clock=clock(snap["now"]),
            gpus=[
                GpuSlot(
                    index=s,
                    node_region=_node_region(s),
                    status=slot_owner[s]["status"] if s in slot_owner else "idle",
                    job_id=slot_owner[s]["id"] if s in slot_owner else None,
                    project=slot_owner[s]["project"] if s in slot_owner else None,
                    over_quota=s in borrowed_slots,
                )
                for s in range(POOL_GPUS)
            ],
            jobs=[
                JobState(
                    id=j["id"], name=j["name"], project=j["project"],
                    category=j["category"], gpus=j["gpus"], priority=j["priority"],
                    preemptible=j["preemptible"], status=j["status"],
                    progress_minutes=j["progress"],
                    checkpointed_minutes=_saved(j),
                    checkpoint_interval_minutes=j["interval"],
                    lost_gpu_minutes=j["lost"], evictions=j["evictions"],
                    waited_minutes=j["waited"], entitled=j["entitled"],
                )
                for j in jobs
            ],
            projects=[
                ProjectState(
                    id=p, name=name, region=f"project-{p}", queue_region=f"queue-{p}",
                    quota=quota,
                    allocated=_allocated(jobs, p),
                    within_quota=min(_allocated(jobs, p), quota),
                    over_quota=max(0, _allocated(jobs, p) - quota),
                    unused_quota=max(0, quota - _allocated(jobs, p)),
                    pending_jobs=sum(
                        j["status"] == "pending" and j["project"] == p for j in jobs
                    ),
                )
                for p, (name, quota) in PROJECTS.items()
            ],
            pool_gpus=POOL_GPUS,
            gpus_allocated=mine.gpus_allocated,
            gpus_idle=mine.gpus_idle,
            gpus_borrowed=sum(over.values()),
            jobs_pending=mine.jobs_pending,
            gpus_terminating=sum(j["gpus"] for j in jobs if j["status"] == "terminating"),
            gpus_idle_while_jobs_wait=mine.gpus_idle_while_jobs_wait,
            guarantees_violated=mine.guarantees_violated,
            owner_wait_minutes=mine.owner_wait_minutes,
            evictions=mine.evictions,
            lost_gpu_minutes=mine.lost_gpu_minutes,
            allocated_gpu_minutes=snap["ledger"]["allocated"],
            idle_gpu_minutes=snap["ledger"]["idle"],
            useful_gpu_minutes=mine.useful_gpu_minutes,
            terminating_gpu_minutes=snap["ledger"]["terminating"],
            counterfactuals=[
                _counters(policy, runs[policy][i]) for policy in POLICIES if policy != "reclaim"
            ],
            elapsed_minutes=snap["now"],
            cycle_cost=(
                costs[i] if costs
                else cycle_cost_for(mine.lost_gpu_minutes - lost_before)
            ),
        ))
    return trace


# --- the prose ---------------------------------------------------------------


def _copy() -> list[tuple[str, str, str]]:
    """(phase, label, description) per tick. The numbers quoted here are
    checked against the trace in tests/test_engine.py."""
    return [
        (
            "quotas", "Three projects, 32 GPUs, nothing running",
            L(
                novice=(
                    "A company owns four server computers built for "
                    "artificial-intelligence work. Each one holds eight "
                    "graphics processors, or GPUs, the chips that train and "
                    "run AI models. That makes 32 GPUs, and they are "
                    "expensive, so three teams share them: Vision, NLP "
                    "(language) and Robotics. A program called NVIDIA Run:ai "
                    "decides which team's work runs on which GPU. An "
                    "administrator has given each team a quota: 12 GPUs for "
                    "Vision, 12 for NLP and 8 for Robotics. The three quotas "
                    "add up to exactly 32. It is seven in the morning and "
                    "nothing is running yet. The question for the day is "
                    "what a quota means. It could be a fence, so a team can "
                    "never use more than its share. Here it is a promise "
                    "that a team can always get its share, which is a "
                    "different thing."
                ),
                plain=(
                    "One pool of 32 GPUs, in four servers of eight, is "
                    "shared by three projects under NVIDIA Run:ai. A project "
                    "is Run:ai's name for a team's allocation, and each one "
                    "has a quota on this pool: Vision 12 GPUs, NLP 12, "
                    "Robotics 8, which add up to 32. At 07:00 nothing has "
                    "been submitted, so all 32 GPUs are idle and nobody is "
                    "waiting. The map shows the three projects at the top "
                    "and the four servers below them. No server belongs to "
                    "a project."
                ),
                standard=(
                    "NVIDIA Run:ai runs on Kubernetes and schedules GPU "
                    "workloads. Its unit of sharing is the project: a team's "
                    "scheduling queue on a node pool (a named set of GPU "
                    "servers), with a deserved quota in GPUs. Projects sit "
                    "inside a department, which has a quota of its own. Here "
                    "one department holds three projects on one node pool of "
                    "32 GPUs: Vision 12, NLP 12, Robotics 8. The quotas sum "
                    "to the pool. At 07:00 nothing is submitted: 32 GPUs "
                    "idle, no workload pending. This trace follows one day "
                    "and counts two things. gpusIdleWhileJobsWait is the "
                    "number of idle GPUs a waiting workload would fit on. "
                    "guaranteesViolated is the number of projects waiting "
                    "for GPUs inside their own quota with nothing being "
                    "freed for them. Both stay at 0, and the table under "
                    "the map runs the same day under two other policies in "
                    "which they do not."
                ),
                technical=(
                    "One node pool: 4 nodes x 8 GPUs = 32. One department, "
                    "three project queues, deserved quota 12 / 12 / 8, sum "
                    "= pool. 07:00, nothing submitted: gpusAllocated 0, "
                    "gpusIdle 32, jobsPending 0. gpusIdleWhileJobsWait 0, "
                    "guaranteesViolated 0. Counterfactual runs (static, "
                    "noreclaim) identical at this step."
                ),
                expert="32 GPUs, quotas 12/12/8, nothing submitted. 0 allocated, 32 idle.",
            ),
        ),
        (
            "inquota", "Morning: the first workloads start inside quota",
            L(
                novice=(
                    "At eight o'clock the day's first work arrives. Vision "
                    "starts a service that answers requests from an app, on "
                    "4 GPUs. NLP's researchers open their notebooks, which "
                    "are interactive workspaces, on 2 GPUs. Robotics starts "
                    "a long training run on 4 GPUs. Each team is well "
                    "inside its quota, so there is nothing to decide: all "
                    "three start at once. Ten GPUs are busy and 22 are idle. "
                    "Notice that the three kinds of work are not treated "
                    "alike. The service and the notebooks are marked as "
                    "work that must not be interrupted, because a person is "
                    "waiting on them. The training run can be stopped and "
                    "restarted later, because it saves its progress as it "
                    "goes. That difference matters this afternoon."
                ),
                plain=(
                    "At 08:00 three workloads are submitted and all start "
                    "immediately, because each fits inside its project's "
                    "quota. Vision runs an inference service on 4 GPUs. NLP "
                    "runs notebooks on 2. Robotics runs a simulation "
                    "training job on 4. Ten GPUs are allocated and 22 are "
                    "idle. The service and the notebooks are "
                    "non-preemptible: once running they are never stopped "
                    "by the scheduler. The training job is preemptible. "
                    "Nobody is waiting, so the idle GPUs cost nothing yet."
                ),
                standard=(
                    "At 08:00 three workloads are submitted and the "
                    "scheduler binds all of them in one cycle, since each "
                    "request is inside its project's deserved quota. Vision "
                    "gets an inference service on 4 GPUs, NLP gets "
                    "notebooks on 2, Robotics a simulation training job on "
                    "4. Run:ai gives each category a default priority: "
                    "deploy 150, build 125, train 40. A priority of 100 or "
                    "more is non-preemptible, which means two things in "
                    "NVIDIA's documentation: the workload is never "
                    "preempted once it runs, and it may run only inside "
                    "deserved quota. Training is preemptible by default. "
                    "gpusAllocated is 10 and gpusIdle 22. No workload is "
                    "pending, so gpusIdleWhileJobsWait is 0 under every "
                    "policy."
                ),
                technical=(
                    "08:00: v-serve (deploy, 150, 4 GPUs), n-notebooks "
                    "(build, 125, 2), r-sim (train, 40, 4) submitted and "
                    "bound in-quota. Allocated 4/12, 2/12, 4/8. "
                    "gpusAllocated 10, gpusIdle 22, gpusBorrowed 0, "
                    "jobsPending 0. Priority >= 100 is non-preemptible and "
                    "in-quota only (NVIDIA docs)."
                ),
                expert="08:00: 3 in-quota starts. 10 allocated, 22 idle, 0 pending.",
            ),
        ),
        (
            "inquota", "Vision fills its quota with an 8-GPU gang",
            L(
                novice=(
                    "At nine Vision starts a bigger training job that needs "
                    "8 GPUs working together. This kind of job is useless "
                    "with 7. If the scheduler handed it GPUs one at a time, "
                    "it could end up holding 5 and waiting for 3 more while "
                    "doing nothing with the 5. So the scheduler treats the "
                    "job as a gang: it gets all 8 at once, or it waits with "
                    "none. Eight are free, so it starts. Vision is now "
                    "using 4 plus 8, which is 12, exactly its quota. "
                    "Eighteen GPUs are busy and 14 are idle. Up to this "
                    "point it would make no difference whether a quota was "
                    "a fence or a promise. Every team is inside its share "
                    "and nobody has asked for more."
                ),
                plain=(
                    "At 09:00 Vision submits a distributed training job "
                    "that needs 8 GPUs at once. Run:ai schedules it as a "
                    "gang: either all 8 are bound together or the job "
                    "stays pending, so it can never sit on part of what it "
                    "needs. Vision is now at 12 of 12 GPUs. The pool has "
                    "18 allocated and 14 idle, and no workload is waiting. "
                    "A static partition of the same pool would look exactly "
                    "the same so far. The two policies part at the next "
                    "step."
                ),
                standard=(
                    "At 09:00 Vision submits a distributed training job of "
                    "8 GPUs. Gang scheduling applies: NVIDIA's documentation "
                    "says the scheduler either binds all of a workload's "
                    "pods together or leaves all of them pending, and "
                    "retries the whole group next cycle. The request fits "
                    "in Vision's quota (4 + 8 = 12) and 8 GPUs are idle, so "
                    "it starts. Vision is at its deserved quota. "
                    "gpusAllocated 18, gpusIdle 14, gpusBorrowed 0. The 14 "
                    "idle GPUs are NLP's unused 10 and Robotics' unused 4. "
                    "The static and no-reclaim runs in the table are still "
                    "identical to this one."
                ),
                technical=(
                    "09:00: v-train (train, 40, 8-GPU gang) bound in-quota; "
                    "all-or-nothing pod group. Vision 12/12. gpusAllocated "
                    "18, gpusIdle 14 (= unused quota 10 NLP + 4 Robotics), "
                    "gpusBorrowed 0, jobsPending 0. All three policies "
                    "identical so far."
                ),
                expert="09:00: 8-GPU gang in-quota. Vision 12/12. 18 allocated, 14 idle.",
            ),
        ),
        (
            "borrow", "Vision borrows 8 idle GPUs over quota",
            L(
                novice=(
                    "At ten Vision wants to try many variations of a model "
                    "at once, a job called a sweep, on 8 more GPUs. Vision "
                    "has already used its whole quota of 12. If a quota "
                    "were a fence, the answer would be no: the sweep would "
                    "wait in line while 14 GPUs sat idle a few metres away, "
                    "because those GPUs are in other teams' shares. Run:ai "
                    "does not work that way. Nobody is using those GPUs, "
                    "so the sweep may borrow 8 of them. There is one "
                    "condition. Borrowed GPUs can be taken back, so only "
                    "work that can survive being stopped is allowed to "
                    "borrow. The sweep is that kind of work. Vision is now "
                    "running on 20 GPUs with a quota of 12. On the map the "
                    "8 borrowed GPUs are drawn with a dashed outline."
                ),
                plain=(
                    "At 10:00 Vision submits a hyperparameter sweep on 8 "
                    "GPUs. Vision is already at its quota, so this request "
                    "is over quota. Run:ai allows it, because the sweep is "
                    "preemptible and 14 GPUs are idle. Vision now holds 20 "
                    "GPUs against a quota of 12, and 8 of them are "
                    "borrowed. The pool has 26 allocated and 6 idle. In "
                    "the static-partition run the same sweep is pending "
                    "while 14 GPUs are idle, and 8 of those idle GPUs are "
                    "exactly what it is waiting for."
                ),
                standard=(
                    "At 10:00 Vision submits a hyperparameter sweep of 8 "
                    "GPUs. Vision is at 12 of 12, so the request is over "
                    "quota. NVIDIA's documentation gives two rules for "
                    "this. Over-quota resources are allocated only after "
                    "all in-quota requests are satisfied, and only "
                    "preemptible workloads may use them. Both hold: nothing "
                    "in quota is pending, and the sweep is a training "
                    "workload. It is bound to 8 idle GPUs. Vision's "
                    "allocation is 20 = 12 within quota + 8 over quota. "
                    "gpusBorrowed is 8, gpusIdle 6, and the ledger still "
                    "closes: borrowed 8 + idle 6 = unused quota 14. Under "
                    "the static partition the sweep waits and "
                    "gpusIdleWhileJobsWait is 8. Here it is 0."
                ),
                technical=(
                    "10:00: v-sweep (train, 40, 8 GPUs) over quota, bound "
                    "after the in-quota pass. Vision 20 = 12 in + 8 over. "
                    "gpusAllocated 26, gpusIdle 6, gpusBorrowed 8; borrowed "
                    "+ idle = unused quota (14). Static run: sweep "
                    "pending, 14 idle, gpusIdleWhileJobsWait 8."
                ),
                expert="10:00: sweep runs 8 over quota. 26 allocated, 6 idle. Static: 8 idle while it waits.",
            ),
        ),
        (
            "borrow", "The pool is full: 10 GPUs on loan from NLP's quota",
            L(
                novice=(
                    "At eleven Robotics sends two more jobs. One needs 4 "
                    "GPUs and fits inside the team's quota of 8. The other "
                    "needs 2 and does not. The scheduler handles them in a "
                    "fixed order. Requests inside a team's own share come "
                    "first, always. Only when those are served does it "
                    "look at requests to borrow. So the 4-GPU job is placed "
                    "first, and then the 2-GPU job borrows the last 2 idle "
                    "GPUs. Now all 32 GPUs are working. Ten of them are on "
                    "loan, 8 to Vision and 2 to Robotics, and all ten come "
                    "out of NLP's share, because NLP is using only 2 of its "
                    "12. NLP has lost nothing by this. It was not using "
                    "them. Whether it has really lost nothing depends on "
                    "what happens when it wants them back."
                ),
                plain=(
                    "At 11:00 Robotics submits a 4-GPU policy training job "
                    "and a 2-GPU exploration run. The scheduler serves the "
                    "in-quota request first, which brings Robotics to 8 of "
                    "8, and then lets the 2-GPU run go over quota on the "
                    "last idle GPUs. All 32 GPUs are allocated. Ten are "
                    "borrowed: 8 by Vision and 2 by Robotics. NLP uses 2 "
                    "of its 12, so the ten borrowed GPUs equal NLP's ten "
                    "unused ones. In the static run two jobs are waiting "
                    "and ten GPUs are idle."
                ),
                standard=(
                    "At 11:00 Robotics submits a policy training job of 4 "
                    "GPUs and an exploration run of 2. Within one "
                    "scheduling cycle the in-quota request is allocated "
                    "first (Robotics 8 of 8), then the over-quota one takes "
                    "the last 2 idle GPUs. gpusAllocated is 32 and gpusIdle "
                    "0. gpusBorrowed is 10: Vision 8, Robotics 2. NLP runs "
                    "2 GPUs of notebooks against a quota of 12, so its "
                    "unused quota is 10, and the identity holds exactly: "
                    "borrowed 10 + idle 0 = unused 10. In a real cluster "
                    "several projects usually compete for the unused GPUs, "
                    "and Run:ai divides them by each project's over-quota "
                    "weight; here they do not run out until this step. The "
                    "static partition has 10 GPUs idle with two workloads "
                    "pending: gpusIdleWhileJobsWait 10."
                ),
                technical=(
                    "11:00: r-policy (4, in-quota) then r-explore (2, over "
                    "quota), same cycle, in-quota first. Robotics 10 = 8 "
                    "in + 2 over. gpusAllocated 32, gpusIdle 0, "
                    "gpusBorrowed 10 = NLP unused quota 10. Static run: "
                    "22 allocated, 10 idle, 2 pending, "
                    "gpusIdleWhileJobsWait 10."
                ),
                expert="11:00: pool full. 10 borrowed (V 8, R 2) = NLP's unused 10. Static: 10 idle, 2 waiting.",
            ),
        ),
        (
            "return", "NLP asks for its quota: a borrower is told to stop",
            L(
                novice=(
                    "At ten past two the NLP team comes back from a "
                    "morning of preparation and submits a training job "
                    "that needs 8 GPUs. NLP is using 2 of its 12, so 8 more "
                    "is well inside its share. But every GPU is busy. This "
                    "is the moment that decides what the quota meant. If "
                    "borrowing were allowed and nothing could be taken "
                    "back, NLP would now wait for somebody else to finish, "
                    "and its quota would have been only a number on a "
                    "screen. Run:ai takes the GPUs back instead. It looks "
                    "for work that is running on borrowed GPUs and picks "
                    "Vision's sweep, which holds 8 of them. The sweep is "
                    "told to stop. It has been running for 250 minutes and "
                    "it last saved its progress at 225. The 2 GPUs Robotics "
                    "borrowed are left alone, because 8 is all NLP asked "
                    "for."
                ),
                plain=(
                    "At 14:10 NLP submits a fine-tuning job on 8 GPUs. "
                    "That is inside NLP's quota (2 + 8 = 10 of 12), but no "
                    "GPU is idle. The scheduler reclaims: it takes back "
                    "GPUs that other projects are using over quota. It "
                    "chooses Vision's sweep, which holds 8 borrowed GPUs, "
                    "and tells it to stop. For this one minute the sweep "
                    "still holds its GPUs and NLP's job is pending. The "
                    "sweep has 250 minutes of work, of which 225 are saved "
                    "in a checkpoint. Robotics keeps its 2 borrowed GPUs, "
                    "since the request needed only 8."
                ),
                standard=(
                    "At 14:10 NLP submits a fine-tuning job of 8 GPUs. NLP "
                    "is at 2 of 12, so the request is in quota, and "
                    "gpusIdle is 0. NVIDIA's documentation calls what "
                    "happens next reclaim: an action between projects that "
                    "takes resources back from queues using them over "
                    "quota. It is distinct from preempt, which is a "
                    "higher-priority workload displacing a lower-priority "
                    "one inside the same project. Reclaim rests on "
                    "fairness between queues, not on priority, and here "
                    "both jobs are priority 40. The victim is Vision's "
                    "sweep: 8 over-quota GPUs, preemptible. It is told to "
                    "stop and gpusTerminating is 8. Its progress is 250 "
                    "minutes and its last periodic checkpoint is at 225. "
                    "Robotics' 2 borrowed GPUs are not touched. "
                    "guaranteesViolated is 0 because the GPUs NLP is owed "
                    "are already on their way; in the no-reclaim run it "
                    "is 1."
                ),
                technical=(
                    "14:10: n-finetune (train, 40, 8 GPUs) in quota (NLP "
                    "2 + 8 <= 12), gpusIdle 0. Reclaim (inter-project; "
                    "preempt is intra-queue): victim v-sweep, 8 over-quota "
                    "GPUs, status terminating, gpusTerminating 8. Progress "
                    "250 min, checkpointed 225. r-explore's 2 over-quota "
                    "GPUs untouched. guaranteesViolated 0 (need 8 <= 8 "
                    "terminating); noreclaim run: 1."
                ),
                expert="14:10: NLP in-quota request, 0 idle. Reclaim picks v-sweep (8 over quota), terminating.",
            ),
        ),
        (
            "reclaim", "Reclaimed: the borrowed GPUs go back to their owner",
            L(
                novice=(
                    "One minute later the sweep is gone from its 8 GPUs "
                    "and NLP's training job is running on them. NLP waited "
                    "one minute for what it was promised. That is the "
                    "guarantee being kept. Now the cost, which is real and "
                    "which falls on the borrower. The sweep had done 250 "
                    "minutes of work but had saved only the first 225. The "
                    "last 25 minutes existed only in the memory of 8 GPUs "
                    "that have just been given to someone else. That work "
                    "is lost and will have to be done again: 25 minutes on "
                    "8 GPUs, which is 200 GPU-minutes. The sweep is not "
                    "cancelled. It goes back into Vision's line and will "
                    "start again from minute 225 when GPUs are free. Had "
                    "it saved more often it would have lost less. The "
                    "playback stays on this step the longest, because this "
                    "is what borrowing costs."
                ),
                plain=(
                    "At 14:11 the sweep has been evicted and NLP's "
                    "fine-tuning job is running on the 8 GPUs it freed. "
                    "NLP is at 10 of 12, Vision is back to 12 of 12, and "
                    "Robotics still has 2 borrowed. NLP waited one minute "
                    "for GPUs inside its own quota. The sweep returns to "
                    "pending and keeps the 225 minutes its last checkpoint "
                    "saved. The 25 minutes after that are lost: 25 minutes "
                    "x 8 GPUs = 200 GPU-minutes. It is pending with no "
                    "idle GPU in the pool, so nothing is idle while it "
                    "waits. In the no-reclaim run NLP is still waiting, "
                    "and will be until 18:00."
                ),
                standard=(
                    "At 14:11 the reclaim is complete. The sweep is "
                    "evicted and, as NVIDIA's documentation describes, "
                    "goes back to pending in its project's queue. NLP's "
                    "job is bound to the 8 GPUs it freed. NLP is at 10 of "
                    "12 and ownerWaitMinutes is 1. This is the guarantee "
                    "honoured, and the price is paid by the borrower. The "
                    "sweep checkpoints every 45 minutes; it had 250 "
                    "minutes of progress and 225 saved, so lostGpuMinutes "
                    "is 25 x 8 = 200. Run:ai documents a way to shrink "
                    "that: a workload can save when it is signalled to "
                    "exit, with 30 seconds by default and up to 5 minutes "
                    "configurable. This sweep has no such hook, which is "
                    "common. Borrowed GPUs fall to 2, on NLP's remaining 2 "
                    "unused. The sweep is pending but gpusIdle is 0, so "
                    "gpusIdleWhileJobsWait stays 0. The no-reclaim run "
                    "loses no work and leaves NLP waiting 230 minutes for "
                    "its own quota."
                ),
                technical=(
                    "14:11: v-sweep evicted to pending, progress rolled "
                    "back 250 -> 225 min; lostGpuMinutes 25 x 8 = 200; "
                    "n-finetune bound to the freed 8. ownerWaitMinutes 1, "
                    "evictions 1, gpusBorrowed 2, gpusIdle 0, jobsPending "
                    "1, gpusIdleWhileJobsWait 0, guaranteesViolated 0. "
                    "cycleCost is derived from the loss and is the trace "
                    "maximum. noreclaim: guaranteesViolated 1 until 18:00."
                ),
                expert="14:11: sweep evicted, 200 GPU-min lost (25 min x 8). NLP 10/12 after a 1-min wait.",
            ),
        ),
        (
            "resume", "The evicted sweep resumes from its checkpoint",
            L(
                novice=(
                    "At six in the evening Vision's first training job "
                    "finishes and gives up its 8 GPUs. The sweep has been "
                    "waiting in Vision's line for 229 minutes, and it "
                    "starts again at once. Nobody had to resubmit it. This "
                    "time it is not borrowing: with the first job gone, "
                    "Vision is using 4 plus 8, which is 12, inside its "
                    "quota. The sweep does not start from the beginning. "
                    "It reads the progress it saved at minute 225 from "
                    "shared storage, a disk that every server can reach, "
                    "and carries on from there. That is why the save has "
                    "to be on shared storage and not on one server's own "
                    "disk: the sweep may come back on different servers "
                    "from the ones it left. All 32 GPUs are busy again."
                ),
                plain=(
                    "At 18:00 Vision's distributed training job completes "
                    "after 540 minutes and frees 8 GPUs. The sweep, "
                    "pending for 229 minutes, is started again "
                    "automatically. Vision is at 4 + 8 = 12, so the sweep "
                    "now runs inside quota and can no longer be reclaimed. "
                    "It loads its checkpoint from shared storage and "
                    "continues from minute 225. The pool is fully "
                    "allocated, with 2 GPUs still borrowed by Robotics. In "
                    "the static run this is the first time the sweep has "
                    "run at all: it waited from 10:00."
                ),
                standard=(
                    "At 18:00 Vision's distributed training job completes "
                    "and frees 8 GPUs. The sweep has been pending for 229 "
                    "minutes; the scheduler binds it in the in-quota pass, "
                    "because Vision is now at 4 + 8 = 12. NVIDIA's "
                    "documentation says Run:ai resumes a preempted "
                    "workload automatically when resources are available, "
                    "that the workload runs the same startup script as the "
                    "first time, and that the script is responsible for "
                    "finding and loading its checkpoint. It also "
                    "recommends shared network storage for checkpoints, "
                    "since the workload may resume on a different node. "
                    "The sweep continues from minute 225. gpusAllocated is "
                    "32, gpusBorrowed 2. Under the static partition the "
                    "sweep starts now for the first time, 480 minutes "
                    "after it was submitted; here it already holds 225 "
                    "minutes of work on 8 GPUs."
                ),
                technical=(
                    "18:00: v-train done (540 min), 8 GPUs freed; v-sweep "
                    "(pending 229 min) bound in-quota, resumes from the "
                    "225-min checkpoint on shared storage. Vision 12/12, "
                    "gpusAllocated 32, gpusBorrowed 2, jobsPending 0. "
                    "Static run: first start of v-sweep, after 480 min "
                    "pending."
                ),
                expert="18:00: v-train done; sweep resumes in-quota from minute 225 after 229 min pending.",
            ),
        ),
        (
            "steady", "Evening: the day's ledger",
            L(
                novice=(
                    "At eight in the evening the small Robotics run "
                    "finishes. Thirty GPUs are busy, 2 are idle, and "
                    "nobody is waiting. Now the day can be added up. With "
                    "Run:ai's rule the pool did 20,312 GPU-minutes of work "
                    "that was kept. With fences between the teams, the "
                    "same requests would have produced 17,440, and the "
                    "small Robotics run would never have started. That is "
                    "about 48 GPU-hours of work that the fences would have "
                    "thrown away as idle time. The price of the better "
                    "result was 200 GPU-minutes of repeated work and a "
                    "one-minute wait for NLP. A third way, lending GPUs "
                    "and never taking them back, would have lost no work "
                    "at all, and NLP would have waited nearly four hours "
                    "for GPUs it was promised. At no step today was a GPU "
                    "idle while a job that could use it waited, and at no "
                    "step was a promise broken. Every number here comes "
                    "from an invented day."
                ),
                plain=(
                    "At 20:00 the Robotics exploration run completes: 30 "
                    "GPUs allocated, 2 idle, nothing pending. Totals for "
                    "the day under Run:ai's policy: 20,312 useful "
                    "GPU-minutes, 4,440 idle, 200 lost to the one "
                    "eviction, and NLP waited 1 minute for its quota. "
                    "Under a static partition the same demand gives 17,440 "
                    "useful GPU-minutes and 7,520 idle, and one job never "
                    "runs. With borrowing and no reclaim nothing is lost "
                    "and NLP waits 230 minutes. The workloads and timings "
                    "are illustrative."
                ),
                standard=(
                    "At 20:00 the exploration run completes: gpusAllocated "
                    "30, gpusIdle 2, jobsPending 0. The day's ledger "
                    "closes exactly. Allocated 20,520 GPU-minutes + idle "
                    "4,440 = 32 GPUs x 780 minutes. Allocated 20,520 = "
                    "useful 20,312 + lost 200 + 8 held during the "
                    "eviction. The static partition, on the same demand, "
                    "delivers 17,440 useful GPU-minutes and idles 7,520, "
                    "with an idle GPU and a waiting workload on every step "
                    "from 10:00. Borrowing without reclaim delivers 20,520 "
                    "and makes NLP wait 230 minutes inside its own quota. "
                    "Run:ai's policy is 2,872 GPU-minutes ahead of the "
                    "fence and 208 behind the free-for-all, and it is the "
                    "only one of the three where both counters are 0 on "
                    "every step. The cost is the borrower's lost work, and "
                    "its size is set by how often the borrower "
                    "checkpoints. PhysicsAIFactory/ works out that "
                    "interval for hardware failures; the arithmetic is the "
                    "same for evictions. The pool, the workloads, and "
                    "every time are illustrative; the rules are from "
                    "NVIDIA's Run:ai documentation."
                ),
                technical=(
                    "20:00: r-explore done. gpusAllocated 30, gpusIdle 2, "
                    "jobsPending 0. Ledger: 20,520 allocated + 4,440 idle "
                    "= 32 x 780; 20,520 = 20,312 useful + 200 lost + 8 "
                    "terminating. Static: 17,440 useful, 7,520 idle, "
                    "r-explore never bound. Noreclaim: 20,520 useful, "
                    "ownerWaitMinutes 230. This run: ownerWaitMinutes 1, "
                    "evictions 1, both hero counters 0 on all 9 steps. "
                    "Figures illustrative."
                ),
                expert="20:00: 20,312 useful GPU-min vs 17,440 static; 200 lost; owner wait 1 min vs 230 without reclaim.",
            ),
        ),
    ]


# --- a learner's scenario (future_enhancements/27) ---------------------------
#
# Everything above plays one fixed day. The functions below run the same
# scheduler (``_cycle``) on a policy, quotas, one checkpoint interval and a
# choice of workloads the reader set (``models.Scenario``). The prose is
# keyed to the time of day, never to a number or to what the scheduler did:
# every count the reader sees is a field of the step, so the words stay true
# whatever was configured. ``simulate()``, ``run()`` and their output are
# untouched.

from .models import RunState, RunSummary, Scenario  # noqa: E402

#: The workload whose checkpoint interval is an input.
SWEEP_ID = "v-sweep"

#: Tick -> phase of a reader's run, by time of day.
RUN_PHASES = (
    "open", "morning", "morning", "midday", "midday",
    "request", "settled", "evening", "close",
)


def scenario_quotas(sc: Scenario) -> dict[str, int]:
    """The three deserved quotas. Robotics has what the other two leave, so
    they always add up to the pool."""
    return {
        "vision": sc.vision_quota,
        "nlp": sc.nlp_quota,
        "robotics": POOL_GPUS - sc.vision_quota - sc.nlp_quota,
    }


def _scenario_jobs(sc: Scenario) -> list[dict]:
    jobs = [j for j in _new_jobs() if j["id"] in sc.workloads]
    for j in jobs:
        if j["id"] == SWEEP_ID:
            j["interval"] = sc.sweep_checkpoint_minutes
    return jobs


def scenario_guarantees_violated(jobs: list[dict], quotas: dict[str, int]) -> int:
    """``guarantees_violated`` for quotas other than the twin's own."""
    incoming = len(_free_slots(jobs)) + sum(
        j["gpus"] for j in jobs if j["status"] == "terminating"
    )
    return len({
        j["project"] for j in jobs
        if j["status"] == "pending" and _is_entitled(jobs, j, quotas)
        and j["gpus"] > incoming
    })


def scenario_run(sc: Scenario, policy: str | None = None) -> list[dict]:
    """The scenario's demand under one policy (the scenario's own unless
    another is named): one snapshot per tick. The loop is ``run``'s, on the
    scenario's workloads and quotas."""
    policy = policy or sc.policy
    quotas = scenario_quotas(sc)
    jobs = _scenario_jobs(sc)
    ledger = dict(allocated=0, idle=0, terminating=0, owner_wait=0)
    snaps: list[dict] = []
    previous = 0
    for now in TICKS:
        dt = now - previous
        previous = now
        held = _allocated(jobs)
        ledger["allocated"] += held * dt
        ledger["idle"] += (POOL_GPUS - held) * dt
        for j in jobs:
            if j["status"] == "running":
                j["progress"] += dt
            elif j["status"] == "terminating":
                ledger["terminating"] += j["gpus"] * dt
            elif j["status"] == "pending":
                j["waited"] += dt
                if j["entitled"]:
                    ledger["owner_wait"] += dt
        finished = []
        for j in jobs:
            if j["status"] == "running" and j["work"] is not None and j["progress"] >= j["work"]:
                j["status"], j["slots"] = "done", []
                finished.append(j["id"])
        submitted = []
        for j in jobs:
            if j["status"] == "unsubmitted" and j["submit"] == now:
                j["status"] = "pending"
                submitted.append(j["id"])
        touched = _cycle(jobs, policy, now, POOL_GPUS, quotas)
        snaps.append(dict(
            now=now,
            jobs=[dict(j, slots=list(j["slots"])) for j in jobs],
            ledger=dict(ledger),
            touched=sorted({*finished, *submitted, *touched}),
            finished=finished,
        ))
    return snaps


def _scenario_counters(policy: str, snap: dict, quotas: dict[str, int]) -> PolicyCounters:
    jobs = snap["jobs"]
    allocated = _allocated(jobs)
    idle = POOL_GPUS - allocated
    pending = _pending(jobs)
    return PolicyCounters(
        policy=policy,
        gpus_allocated=allocated,
        gpus_idle=idle,
        jobs_pending=len(pending),
        gpus_idle_while_jobs_wait=idle_while_jobs_wait(idle, [j["gpus"] for j in pending]),
        guarantees_violated=scenario_guarantees_violated(jobs, quotas),
        owner_wait_minutes=snap["ledger"]["owner_wait"],
        evictions=sum(j["evictions"] for j in jobs),
        lost_gpu_minutes=sum(j["lost"] for j in jobs),
        useful_gpu_minutes=sum(j["gpus"] * j["progress"] for j in jobs),
        idle_gpu_minutes=snap["ledger"]["idle"],
    )


# One label and one description per phase. No numbers: the tables carry them.
_RUN_COPY: dict[str, tuple[str, str]] = {
    "open": (
        "The day opens with your quotas",
        L(
            standard=(
                "The pool is idle and nothing has been submitted. The three "
                "project blocks show the quotas you set; Robotics has "
                "whatever Vision and NLP left, so the three add up to the "
                "pool. The policy you chose runs the day, and the table "
                "under the map runs the same day under the other two."
            ),
            novice=(
                "It is early and no work has been sent in yet, so every "
                "graphics processor is free. Each team has been promised a "
                "share of the pool. You set two of the shares, and the "
                "third team gets whatever is left, so the three shares "
                "together are exactly the whole pool. The rule you picked "
                "for sharing will run the day. The table under the map "
                "shows how the same day goes under the two other rules."
            ),
            expert="Idle pool, your quotas, your policy. The other two policies ride as counterfactuals.",
        ),
    ),
    "morning": (
        "Morning: the first workloads are submitted",
        L(
            standard=(
                "The first workloads have been submitted. A workload whose "
                "GPUs fit inside what is left of its project's quota is "
                "allocated before anything else. Read each project's "
                "allocated count against its quota, and the workload table "
                "for anything already pending."
            ),
            novice=(
                "The teams have started sending in work. A job that fits "
                "inside its own team's share is always placed first. Look "
                "at each team's block to see how many graphics processors "
                "it is using compared with its share, and look at the "
                "table of jobs to see whether anything is already waiting."
            ),
            expert="First submissions. In-quota requests are allocated first; compare allocated with quota.",
        ),
    ),
    "midday": (
        "Late morning: demand passes the quotas",
        L(
            standard=(
                "More has been submitted than some quotas cover. What "
                "happens to a workload beyond its project's quota depends "
                "on the policy: a fence leaves it pending beside idle "
                "GPUs, and the other two let it borrow them if it can be "
                "interrupted. The first hero counter shows idle GPUs that "
                "a waiting workload would fit on."
            ),
            novice=(
                "By now some teams have asked for more than their share. "
                "What happens next depends on the rule you chose. If a "
                "share is a fence, the extra job waits, even when "
                "graphics processors are standing free. Under the other "
                "two rules the job may borrow free ones, as long as it is "
                "a job that can be stopped later. The first counter in "
                "the telemetry counts free processors that a waiting job "
                "could have used."
            ),
            expert="Demand exceeds quota. Fence: pending beside idle GPUs. Otherwise preemptible work borrows.",
        ),
    ),
    "request": (
        "Afternoon: a request arrives to a busy pool",
        L(
            standard=(
                "A large request has arrived late. If it fits inside its "
                "project's quota it is entitled to GPUs. With idle GPUs "
                "it starts at once. With none, a policy with reclaim "
                "tells a borrower to stop, and one without leaves the "
                "owner waiting. The second hero counter shows projects "
                "waiting inside their own quota with nothing being freed."
            ),
            novice=(
                "Late in the day a team sends in a big job. If the job "
                "fits inside that team's promised share, the team has a "
                "right to the processors. If some are free, the job "
                "starts straight away. If none are free, it depends on "
                "the rule: one rule tells a borrower to stop and hand "
                "them back, and another leaves the team waiting for what "
                "it was promised. The second counter in the telemetry "
                "counts teams left waiting like that."
            ),
            expert="Late request. Entitled and no idle GPUs: reclaim evicts a borrower, or the owner waits.",
        ),
    ),
    "settled": (
        "One minute later: what the scheduler did",
        L(
            standard=(
                "A minute has passed, which is how long an eviction takes "
                "in this twin. A workload that was told to stop is back "
                "in its queue and keeps only what its last checkpoint "
                "saved. The work lost counter shows what was thrown "
                "away, and the workload table shows who is waiting now."
            ),
            novice=(
                "One minute has gone by. In this model that is how long "
                "it takes to stop a job and free its processors. A job "
                "that was stopped goes back to waiting. It keeps the "
                "progress it had saved the last time it wrote a "
                "checkpoint and loses whatever it did after that. The "
                "telemetry shows how much work was lost, and the table "
                "of jobs shows who is waiting now."
            ),
            expert="Eviction complete. Progress since the last checkpoint is lost; see who is pending.",
        ),
    ),
    "evening": (
        "Evening: capacity comes back",
        L(
            standard=(
                "The first long training run has finished and its GPUs "
                "are free. Whatever was pending and fits can start, and "
                "an evicted workload resumes from its checkpoint. The "
                "waited column of the workload table shows what the "
                "afternoon cost each workload."
            ),
            novice=(
                "A long job has finished and given back its processors. "
                "Jobs that were waiting can start if they fit, and a job "
                "that was stopped earlier picks up from the progress it "
                "had saved. The table of jobs has a column for how long "
                "each one waited, which shows what the afternoon cost."
            ),
            expert="Capacity returns. Pending work starts; evicted work resumes from its checkpoint.",
        ),
    ),
    "close": (
        "End of day: the ledger",
        L(
            standard=(
                "The day's ledger. Useful GPU-hours are the work that was "
                "done and kept, idle GPU-hours are capacity nobody used, "
                "and lost GPU-minutes are work an eviction threw away. "
                "Compare your row of the policy table with the other "
                "two. Every figure is illustrative."
            ),
            novice=(
                "The day is over and this is the final count. Useful "
                "hours are work that was done and kept. Idle hours are "
                "processors that stood free. Lost minutes are work that "
                "was thrown away when a job was stopped. The table under "
                "the map puts your rule next to the other two so you can "
                "compare them. All of the figures are made up to show "
                "how the rules behave."
            ),
            expert="Closing ledger: useful, idle and lost, against the other two policies. Illustrative.",
        ),
    ),
}


def simulate_scenario(sc: Scenario) -> list[RunState]:
    """A learner's scenario as a trace. Pure and deterministic."""
    quotas = scenario_quotas(sc)
    runs = {policy: scenario_run(sc, policy) for policy in POLICIES}
    trace: list[RunState] = []
    for i, snap in enumerate(runs[sc.policy]):
        jobs = snap["jobs"]
        before = runs[sc.policy][i - 1] if i else None
        over = over_quota_gpus(jobs, quotas)
        slot_owner = {s: j for j in _holding(jobs) for s in j["slots"]}
        borrowed_slots = {
            s for j in _holding(jobs) for s in j["slots"][j["gpus"] - over[j["id"]]:]
        }
        mine = _scenario_counters(sc.policy, snap, quotas)
        label, description = _RUN_COPY[RUN_PHASES[i]]
        trace.append(RunState(
            step=i,
            phase=RUN_PHASES[i],
            label=label,
            description=description,
            active_regions=_active(snap, before),
            clock=clock(snap["now"]),
            gpus=[
                GpuSlot(
                    index=s,
                    node_region=_node_region(s),
                    status=slot_owner[s]["status"] if s in slot_owner else "idle",
                    job_id=slot_owner[s]["id"] if s in slot_owner else None,
                    project=slot_owner[s]["project"] if s in slot_owner else None,
                    over_quota=s in borrowed_slots,
                )
                for s in range(POOL_GPUS)
            ],
            jobs=[
                JobState(
                    id=j["id"], name=j["name"], project=j["project"],
                    category=j["category"], gpus=j["gpus"], priority=j["priority"],
                    preemptible=j["preemptible"], status=j["status"],
                    progress_minutes=j["progress"],
                    checkpointed_minutes=checkpointed(j["progress"], j["interval"]),
                    checkpoint_interval_minutes=j["interval"],
                    lost_gpu_minutes=j["lost"], evictions=j["evictions"],
                    waited_minutes=j["waited"], entitled=j["entitled"],
                )
                for j in jobs
            ],
            projects=[
                ProjectState(
                    id=p, name=PROJECTS[p][0], region=f"project-{p}",
                    queue_region=f"queue-{p}", quota=quota,
                    allocated=_allocated(jobs, p),
                    within_quota=min(_allocated(jobs, p), quota),
                    over_quota=max(0, _allocated(jobs, p) - quota),
                    unused_quota=max(0, quota - _allocated(jobs, p)),
                    pending_jobs=sum(
                        j["status"] == "pending" and j["project"] == p for j in jobs
                    ),
                )
                for p, quota in quotas.items()
            ],
            pool_gpus=POOL_GPUS,
            gpus_allocated=mine.gpus_allocated,
            gpus_idle=mine.gpus_idle,
            gpus_borrowed=sum(over.values()),
            jobs_pending=mine.jobs_pending,
            gpus_terminating=sum(j["gpus"] for j in jobs if j["status"] == "terminating"),
            gpus_idle_while_jobs_wait=mine.gpus_idle_while_jobs_wait,
            guarantees_violated=mine.guarantees_violated,
            owner_wait_minutes=mine.owner_wait_minutes,
            evictions=mine.evictions,
            lost_gpu_minutes=mine.lost_gpu_minutes,
            allocated_gpu_minutes=snap["ledger"]["allocated"],
            idle_gpu_minutes=snap["ledger"]["idle"],
            useful_gpu_minutes=mine.useful_gpu_minutes,
            terminating_gpu_minutes=snap["ledger"]["terminating"],
            counterfactuals=[
                _scenario_counters(policy, runs[policy][i], quotas)
                for policy in POLICIES if policy != sc.policy
            ],
            elapsed_minutes=snap["now"],
            cycle_cost=1,
            policy=sc.policy,
        ))
    return trace


def scenario_summary(sc: Scenario) -> RunSummary:
    """The day's totals for the scenario's own policy."""
    trace = simulate_scenario(sc)
    last = trace[-1]
    quotas = scenario_quotas(sc)

    def waited(project: str) -> int:
        return sum(j.waited_minutes for j in last.jobs if j.project == project)

    return RunSummary(
        policy=sc.policy,
        vision_quota=quotas["vision"],
        nlp_quota=quotas["nlp"],
        robotics_quota=quotas["robotics"],
        workloads_submitted=sum(j.status != "unsubmitted" for j in last.jobs),
        useful_gpu_minutes=last.useful_gpu_minutes,
        lost_gpu_minutes=last.lost_gpu_minutes,
        idle_gpu_minutes=last.idle_gpu_minutes,
        evictions=last.evictions,
        owner_wait_minutes=last.owner_wait_minutes,
        peak_idle_while_jobs_wait=max(s.gpus_idle_while_jobs_wait for s in trace),
        peak_guarantees_violated=max(s.guarantees_violated for s in trace),
        vision_wait_minutes=waited("vision"),
        nlp_wait_minutes=waited("nlp"),
        robotics_wait_minutes=waited("robotics"),
        elapsed_minutes=last.elapsed_minutes,
    )


def scenario_pool(sc: Scenario) -> PoolInfo:
    """The setup as the scenario has it: its quotas and its workloads."""
    quotas = scenario_quotas(sc)
    return PoolInfo(
        name=POOL_INFO.name,
        pool_gpus=POOL_GPUS,
        nodes=NODES,
        gpus_per_node=GPUS_PER_NODE,
        projects=[
            ProjectInfo(id=p, name=PROJECTS[p][0], quota=q) for p, q in quotas.items()
        ],
        jobs=[
            j.model_copy(update={"checkpoint_interval_minutes": sc.sweep_checkpoint_minutes})
            if j.id == SWEEP_ID else j
            for j in POOL_INFO.jobs if j.id in sc.workloads
        ],
        policies=POOL_INFO.policies,
    )
