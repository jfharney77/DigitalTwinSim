"""A maintenance-window planner for the baseline's reboots (DCI-150). Pure.

The trace rolls the staged reboots in lock-step waves: wave k is the k-th
server holding staged updates of every group, and the next wave waits for
the slowest server of the one before. On the twin's six servers that costs
nothing (52 minutes either way). On a bigger fleet it does, and this module
shows where:

1. **Lock-step waves cost the sum of maxima; independent groups cost the
   maximum of sums.** Groups that do not depend on each other can roll on
   their own clocks.
2. **How many servers a group may lose at once is a capacity rule.** A group
   of ``n`` servers at utilization ``u`` whose survivors may run at most
   ``c`` may lose ``k = n - ceil(n*u/c)``, never fewer than none. ``c`` is
   0.9 by default, an estimate, not a Dell figure. A pair at 50 % gives
   ``k = 0``: the group cannot be patched without moving load first, and the
   planner says so instead of scheduling it.
3. **Within a group the schedule is identical-machine scheduling.** With
   ``k`` lanes, longest-processing-time-first (LPT) finishes within
   ``4/3 - 1/(3k)`` of the optimum (Graham, 1969); the lower bound
   ``max(ceil(sum/k), max)`` is reported beside it. A window of ``W``
   minutes holds whole reboots only: reboots are packed first-fit-decreasing
   into lane-windows of ``W`` and ``k`` lane-windows make one window.

What OME itself offers, read 2026-12-10: Dell KB 000144728 lists three ways
to run an update job (Update Now, Schedule Later, and "Stage for next server
reboot"), and the ``dellemc.openmanage.ome_firmware`` Ansible module exposes
``schedule`` (RebootNow, StageForNextReboot) and ``reboot_type``. Neither
describes a per-group concurrency limit or a rolling order, so the rule here
is this twin's reading of how an operator would use staged jobs, not an OME
setting. Groups are treated as independent; an order between groups (a
database before its application tier) is left out of this first version.

Reboot minutes are the engine's illustrative ``8 + 9 x updates``.

Sources read 2026-12-10 (opened):
https://www.dell.com/support/kbdoc/en-us/000144728/how-to-create-a-firmware-baseline-and-update-firmware-in-dell-emc-openmanage-enterprise-ome
https://docs.ansible.com/ansible/latest/collections/dellemc/openmanage/ome_firmware_module.html
The OME 4.8 user's guide (cited in anatomy.py) was not re-read for this item.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .engine import (
    _FLEET,
    _NEEDS_REBOOT,
    REBOOT_BASE_MINUTES,
    REBOOT_MINUTES_PER_UPDATE,
)
from .models import GroupPlan, Plan, PlanServer

#: Estimate, not a Dell figure: the highest utilization the surviving servers
#: of a group may run at while some of the group is down.
DEFAULT_CEILING = 0.9
DEFAULT_WINDOW_MINUTES = 120

#: The seeded fleet: three groups of sixteen, one to three reboot-requiring
#: updates each, drawn from a fixed 32-bit xorshift stream.
SEEDED_GROUPS = ("Web", "Database", "Virtualization")
SEEDED_PER_GROUP = 16
SEED = 150

RULE_NOTE = (
    "OME stages updates for the next reboot or runs them at a scheduled time; "
    "the guides read do not describe a per-group concurrency limit, so how many "
    "servers go down at once here is this twin's capacity rule, not an OME setting."
)


@dataclass(frozen=True)
class Server:
    id: str
    group: str
    updates: int  # reboot-requiring updates staged


@dataclass(frozen=True)
class GroupLoad:
    group: str
    utilization: float  # 0..1


# --- the arithmetic ----------------------------------------------------------


def reboot_minutes(s: Server) -> int:
    """Minutes out of service for a reboot that applies ``s.updates`` updates."""
    return REBOOT_BASE_MINUTES + REBOOT_MINUTES_PER_UPDATE * s.updates


def down_allowed(n: int, u: float, c: float = DEFAULT_CEILING) -> int:
    """How many of ``n`` servers at utilization ``u`` may be down at once if
    the survivors may run at most ``c``. The tiny tolerance keeps float noise
    (0.6/0.9*9 = 6.000000000000001) from costing a server."""
    if n <= 0:
        return 0
    needed = math.ceil(n * u / c - 1e-9)
    return max(0, n - max(needed, 0 if u == 0 else 1))


def lockstep_waves(servers: list[Server]) -> list[int]:
    """Today's rule: wave k is the k-th server of every group; each wave's
    length is its slowest member's reboot."""
    by_group: dict[str, list[Server]] = {}
    for s in servers:
        if s.updates > 0:
            by_group.setdefault(s.group, []).append(s)
    depth = max((len(v) for v in by_group.values()), default=0)
    return [
        max(reboot_minutes(v[k]) for v in by_group.values() if len(v) > k)
        for k in range(depth)
    ]


def lockstep_minutes(servers: list[Server]) -> int:
    return sum(lockstep_waves(servers))


def group_schedule(jobs: list[int], k: int) -> list[list[int]]:
    """LPT: longest reboot first, each onto the lane that frees up first.
    Never more lanes than jobs."""
    lanes: list[list[int]] = [[] for _ in range(max(0, min(k, len(jobs))))]
    if not lanes:
        return []
    for t in sorted(jobs, reverse=True):
        lane = min(range(len(lanes)), key=lambda i: (sum(lanes[i]), i))
        lanes[lane].append(t)
    return lanes


def makespan(lanes: list[list[int]]) -> int:
    return max((sum(lane) for lane in lanes), default=0)


def lower_bound(jobs: list[int], k: int) -> int:
    if not jobs or k <= 0:
        return 0
    return max(math.ceil(sum(jobs) / k), max(jobs))


def windows(jobs: list[int], k: int, window_min: int) -> list[list[list[int]]]:
    """Pack whole reboots into windows of ``window_min`` minutes with ``k``
    lanes each: first-fit-decreasing into lane-windows, then ``k`` lane-windows
    to a window. Raises ``ValueError`` if a reboot is longer than the window
    or ``k`` is zero with work to do."""
    if not jobs:
        return []
    if k <= 0:
        raise ValueError("no server may go down")
    if max(jobs) > window_min:
        raise ValueError(f"a {max(jobs)}-minute reboot does not fit a {window_min}-minute window")
    bins: list[list[int]] = []
    for t in sorted(jobs, reverse=True):
        for b in bins:
            if sum(b) + t <= window_min:
                b.append(t)
                break
        else:
            bins.append([t])
    return [bins[i:i + k] for i in range(0, len(bins), k)]


# --- fleets --------------------------------------------------------------------


def todays_fleet() -> list[Server]:
    """The engine's six servers, with the reboot-requiring updates each one
    stages (the iDRAC's own firmware applies at once and costs no reboot)."""
    return [
        Server(dev_id, group, sum(1 for c in behind if _NEEDS_REBOOT[c]))
        for dev_id, group, behind in _FLEET
    ]


def _xorshift32(state: int) -> int:
    state ^= (state << 13) & 0xFFFFFFFF
    state ^= state >> 17
    state ^= (state << 5) & 0xFFFFFFFF
    return state & 0xFFFFFFFF


def seeded_fleet(seed: int = SEED) -> list[Server]:
    """Forty-eight servers, three groups of sixteen, one to three updates each."""
    state = seed or 1
    out = []
    for group in SEEDED_GROUPS:
        for i in range(SEEDED_PER_GROUP):
            state = _xorshift32(state)
            out.append(Server(f"{group.lower()[:3]}-{i + 1:02d}", group, 1 + state % 3))
    return out


# --- the plan ------------------------------------------------------------------


def _by_minutes(lanes_of_minutes: list[list[int]], pool: list[Server]) -> list[list[PlanServer]]:
    """Put server names back on a schedule built from minutes."""
    left = sorted(pool, key=lambda s: (-reboot_minutes(s), s.id))
    out = []
    for lane in lanes_of_minutes:
        named = []
        for t in lane:
            i = next(j for j, s in enumerate(left) if reboot_minutes(s) == t)
            s = left.pop(i)
            named.append(PlanServer(id=s.id, group=s.group, updates=s.updates, minutes=t))
        out.append(named)
    return out


def plan(
    servers: list[Server],
    loads: list[GroupLoad] = (),
    window_min: int = DEFAULT_WINDOW_MINUTES,
    c: float = DEFAULT_CEILING,
    *,
    max_down: int | None = None,
    fleet: str = "today",
) -> Plan:
    """Schedule every group on its own clock. ``k`` per group is ``max_down``
    if given, else the capacity rule for a group with a load, else 1 (the
    trace's own rule)."""
    load = {g.group: g.utilization for g in loads}
    groups: dict[str, list[Server]] = {}
    for s in servers:
        groups.setdefault(s.group, []).append(s)

    out: list[GroupPlan] = []
    for name, members in groups.items():
        n = len(members)
        u = load.get(name)
        if max_down is not None:
            k = min(max_down, n)
        elif u is not None:
            k = down_allowed(n, u, c)
        else:
            k = 1
        work = [s for s in members if s.updates > 0]
        jobs = [reboot_minutes(s) for s in work]
        blocked = None
        lanes: list[list[PlanServer]] = []
        packed: list[list[list[PlanServer]]] = []
        span = bound = 0
        if jobs and k == 0:
            blocked = (
                f"This group cannot be patched without moving load: {n} servers at "
                f"{round(u * 100)}% leave none to spare under a {round(c * 100)}% ceiling."
            )
        elif jobs:
            minute_lanes = group_schedule(jobs, k)
            lanes = _by_minutes(minute_lanes, work)
            span = makespan(minute_lanes)
            bound = lower_bound(jobs, k)
            if max(jobs) > window_min:
                blocked = (
                    f"A {max(jobs)}-minute reboot does not fit a {window_min}-minute window."
                )
            else:
                packed = _name_windows(windows(jobs, k, window_min), work)
        out.append(GroupPlan(
            group=name, servers=n, utilization=u, down_allowed=k,
            lanes=lanes, makespan=span, lower_bound=bound,
            windows=packed, blocked=blocked,
        ))

    scheduled = [g for g in out if g.blocked is None and g.windows]
    return Plan(
        fleet=fleet,
        window_minutes=window_min,
        ceiling=c,
        lockstep_minutes=lockstep_minutes(servers),
        lockstep_waves=lockstep_waves(servers),
        independent_minutes=max((g.makespan for g in out if g.blocked is None), default=0),
        independent_lower_bound=max((g.lower_bound for g in out if g.blocked is None), default=0),
        windows_needed=max((len(g.windows) for g in scheduled), default=None),
        groups=out,
        rule_note=RULE_NOTE,
    )


def _name_windows(
    packed: list[list[list[int]]], work: list[Server]
) -> list[list[list[PlanServer]]]:
    left = sorted(work, key=lambda s: (-reboot_minutes(s), s.id))
    named_windows = []
    for window in packed:
        named_lanes = []
        for lane in window:
            named = []
            for t in lane:
                i = next(j for j, s in enumerate(left) if reboot_minutes(s) == t)
                s = left.pop(i)
                named.append(PlanServer(id=s.id, group=s.group, updates=s.updates, minutes=t))
            named_lanes.append(named)
        named_windows.append(named_lanes)
    return named_windows


def plan_for(
    fleet: str,
    loads: list[GroupLoad] = (),
    window_min: int = DEFAULT_WINDOW_MINUTES,
    c: float = DEFAULT_CEILING,
    max_down: int | None = None,
) -> Plan:
    servers = todays_fleet() if fleet == "today" else seeded_fleet()
    return plan(servers, loads, window_min, c, max_down=max_down, fleet=fleet)
