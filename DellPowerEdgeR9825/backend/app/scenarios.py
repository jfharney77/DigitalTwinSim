"""One R9825 fails after the old row is gone: pure traces beside the project.

``engine.simulate()`` is the consolidation. This module starts where it ends,
under the same rules: no FastAPI, no IO, no timers, no randomness. Two
scenarios: **lone-server-fails** (13 to 1) and **one-of-two-fails** (13 to 2).

The ledger is the engine's own: each step builds a consolidation ``Plan`` with
the workloads the R9825s are running, so ``engine.stranded`` counts the ones
nobody is running. No new source. The assumptions, all this twin's:

* the virtual machines' disks are on shared storage, so a surviving server can
  start them; with local disks it could start none;
* every workload takes 48 GB (384 GB an old server over 8 workloads), with no
  memory overcommit and no reserve for the hypervisor;
* 32 slots filled with one DIMM size, 128 or 256 GB;
* the hours, and the watts, are illustrative; a failed server draws nothing.

A failed host's workloads are started again from storage. Nothing is moved
live, during the fault or back afterwards.
"""

from __future__ import annotations

from typing import NamedTuple

from .engine import (
    CORES_PER_WORKLOAD,
    NEW_CORES,
    NEW_IDLE_W,
    NEW_RU,
    NEW_SERVER,
    NEW_W_PER_CORE,
    OLD_SERVERS,
    WORKLOADS_PER_OLD,
    WORKLOADS_TOTAL,
    Plan,
    old_watts,
    rack_units,
    retired,
    stranded,
)
from .leveling import L
from .models import FaultState, Scenario

HEALTHY = "consolidation"
LONE = "lone-server-fails"
PAIR = "one-of-two-fails"

DIMM_SLOTS = 32                  # Dell
DIMM_SIZES_GB = (128, 256)
MEMORY_PER_OLD_GB = 384          # illustrative
MEMORY_PER_WORKLOAD_GB = MEMORY_PER_OLD_GB // WORKLOADS_PER_OLD   # 48
MEMORY_NEEDED_GB = WORKLOADS_TOTAL * MEMORY_PER_WORKLOAD_GB       # 4,992
#: The hour of each step, counted from before the fault. Illustrative.
HOURS = (0, 1, 2, 3, 24)


def memory_installed_gb(dimm_gb: int) -> int:
    return DIMM_SLOTS * dimm_gb


def capacity(dimm_gb: int) -> int:
    """Workloads one R9825 can run: whichever of cores and memory ends first."""
    return min(
        NEW_CORES // CORES_PER_WORKLOAD,
        memory_installed_gb(dimm_gb) // MEMORY_PER_WORKLOAD_GB,
    )


class FaultPlan(NamedTuple):
    """Where things are at one step. The drawn R9825 comes first."""

    running: tuple[int, ...]   # workloads running on each R9825
    up: tuple[bool, ...]       # which R9825s are working
    restarts: int              # unplanned starts so far


def lone_plans() -> list[FaultPlan]:
    """One server holding everything. It needs 256 GB DIMMs to have got there."""
    n = WORKLOADS_TOTAL
    return [
        FaultPlan((n,), (True,), 0),    # running
        FaultPlan((0,), (False,), 0),   # fault
        FaultPlan((0,), (False,), 0),   # restart: there is nowhere to
        FaultPlan((0,), (False,), 0),   # degraded
        FaultPlan((n,), (True,), n),    # repaired
    ]


def pair_plans(dimm_gb: int) -> list[FaultPlan]:
    """Two servers sharing the load; the second one fails."""
    half = WORKLOADS_TOTAL // 2
    survivor = min(capacity(dimm_gb), WORKLOADS_TOTAL)
    moved = survivor - half
    left = WORKLOADS_TOTAL - survivor
    return [
        FaultPlan((half, half), (True, True), 0),          # running
        FaultPlan((half, 0), (True, False), 0),            # fault
        FaultPlan((survivor, 0), (True, False), moved),    # restart
        FaultPlan((survivor, 0), (True, False), moved),    # degraded
        # What did not fit starts on the repaired server; nothing moves back.
        FaultPlan((survivor, left), (True, True), moved + left),
    ]


def ledger_plan(plan: FaultPlan) -> Plan:
    """The engine's plan for this step: old row empty, off and pulled."""
    return Plan(
        (0,) * OLD_SERVERS, (False,) * OLD_SERVERS, OLD_SERVERS,
        sum(plan.running), "online",
    )


def _state(plan: FaultPlan, *, dimm_gb: int, step: int, phase: str,
           label: str, description: str, cycle_cost: int = 1) -> FaultState:
    base = ledger_plan(plan)
    down = stranded(base)
    pair = len(plan.up) == 2
    watts = sum(
        NEW_IDLE_W + NEW_W_PER_CORE * n * CORES_PER_WORKLOAD
        for n, up in zip(plan.running, plan.up) if up
    )
    lit = ["new-3u", *NEW_SERVER] if plan.up[0] else []
    if lit and phase == "restart":
        lit = ["dc-network", *lit]
    limited = "" if not down else ("memory" if any(plan.up) else "no server")
    return FaultState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=lit,
        workloads_total=WORKLOADS_TOTAL,
        workloads_on_old=0,
        workloads_on_new=sum(plan.running),
        old_per_server=list(base.on_old),
        old_powered_per_server=list(base.powered),
        workloads_stranded=down,
        planned_restarts=WORKLOADS_TOTAL,   # the consolidation's own moves
        old_servers_powered=0,
        old_servers_retired=retired(base),
        cores_online_new=NEW_CORES * sum(plan.up),
        cores_committed_new=sum(plan.running) * CORES_PER_WORKLOAD,
        old_watts=old_watts(base),
        new_watts=watts,
        total_watts=watts,
        rack_units_occupied=rack_units(base) + (NEW_RU if pair else 0),
        elapsed_hours=HOURS[step],
        cycle_cost=cycle_cost,
        workloads_down=down,
        unplanned_restarts=plan.restarts,
        server_up=list(plan.up),
        server_workloads=list(plan.running),
        memory_needed_gb=MEMORY_NEEDED_GB,
        memory_on_survivor_gb=memory_installed_gb(dimm_gb) if pair else 0,
        memory_used_on_survivor_gb=(
            plan.running[0] * MEMORY_PER_WORKLOAD_GB if pair else 0
        ),
        limited_by=limited,
    )


def simulate_lone() -> list[FaultState]:
    """13 to 1, then the one server stops. 256 GB DIMMs, the size that holds 104."""
    p = lone_plans()
    text = [
        ("running", "One server is carrying all 104 workloads", L(
            novice=(
                "This is the end of the consolidation. The old servers have "
                "been taken away and one new server runs all 104 programs. It "
                "uses 416 of its 512 cores, and its memory is big enough "
                "because every slot holds a large 256 GB module."
            ),
            plain=(
                "The consolidated state: 104 workloads on one R9825, 416 of "
                "512 cores committed, 4,992 GB of memory in use out of "
                "8,192 GB. There is no second server and no old row."
            ),
            standard=(
                "Thirteen to one, finished: one R9825 runs 104 workloads on "
                "416 of 512 cores. They need 4,992 GB at 48 GB each "
                "(illustrative), so this build has 256 GB in every slot; 128 "
                "GB modules could not have held them. The old row is gone."
            ),
            technical=(
                "13:1 steady state. 104 workloads, 416 of 512 cores, 4,992 of "
                "8,192 GB (32 x 256). No failover host, no legacy row."
            ),
            expert="13:1. 104 on one host, 416c, 4,992 GB. No spare.",
        )),
        ("fault", "The system board fails: all 104 workloads stop", L(
            novice=(
                "One part inside the server breaks, the main circuit board "
                "that everything plugs into, and the whole server stops. All "
                "104 programs stop with it, at the same moment. Before the "
                "consolidation a broken server stopped 8."
            ),
            plain=(
                "The system board fails and the server stops. Workloads down "
                "goes from 0 to 104. In the old row the same fault would "
                "have stopped 8."
            ),
            standard=(
                "One fault, one board, and the server is dark: all 104 "
                "workloads stop together. The same fault in the old row would "
                "have stopped 8. Nothing was lost from the ledger; all 104 "
                "are counted as down."
            ),
            technical=(
                "Host failure (system board). workloadsDown 104 of 104; the "
                "failure domain was 8 per host before."
            ),
            expert="Board fault. 104 down, was 8 per host.",
        )),
        ("restart", "There is nowhere to start them", L(
            novice=(
                "The programs' disks are safe on shared storage, a separate "
                "box the servers read from. But a program needs a server to "
                "run on, and there is no other one. The old servers have been "
                "removed. Nothing restarts."
            ),
            plain=(
                "The disks are on shared storage (assumed), so any server "
                "could start these workloads. There is no other server: the "
                "old row was pulled. Unplanned restarts stays at 0."
            ),
            standard=(
                "Failover has nothing to fail over to. The workloads' disks "
                "are on shared storage (assumed), so a second host could "
                "start them, but there is none: the way back was powered off "
                "and pulled. Unplanned restarts 0, down 104."
            ),
            technical=(
                "HA restart: no candidate host. Shared storage intact. "
                "unplannedRestarts 0, workloadsDown 104."
            ),
            expert="No HA target. 0 restarted, 104 down.",
        )),
        ("degraded", "Everything waits for the repair", L(
            novice=(
                "The 104 programs stay off while the server waits to be "
                "repaired. How long that takes depends on spare parts and on "
                "the support bought; the hours shown here are only an "
                "example."
            ),
            plain=(
                "All 104 stay down until the server is repaired. The twin "
                "gives no real repair time; the hours are illustrative."
            ),
            standard=(
                "The outage lasts as long as the repair does. All 104 remain "
                "down and no action inside the rack changes that. Repair time "
                "here is illustrative."
            ),
            technical="Outage = time to repair (illustrative). 104 down.",
            expert="Waiting on repair. 104 down.",
        )),
        ("repaired", "Repaired: 104 workloads started again", L(
            novice=(
                "The board is replaced and the server comes back. All 104 "
                "programs are started afresh from their disks. None carried "
                "on where it left off: whatever a program held only in "
                "memory was gone when the server stopped."
            ),
            plain=(
                "The server is repaired and boots. All 104 workloads are "
                "started again from shared storage: 104 unplanned restarts. "
                "Nothing was moved live, because the failed host had nothing "
                "running to move."
            ),
            standard=(
                "The repaired server boots and starts all 104 workloads from "
                "shared storage, 104 unplanned restarts on top of the 104 "
                "planned ones. A failed host has no running state to move, so "
                "these are cold starts."
            ),
            technical=(
                "Repair, boot, cold start of 104 from shared storage. "
                "unplannedRestarts 104. No live migration."
            ),
            expert="Repaired. 104 cold starts.",
        )),
    ]
    return [
        _state(p[i], dimm_gb=256, step=i, phase=phase, label=label,
               description=desc)
        for i, (phase, label, desc) in enumerate(text)
    ]


def simulate_pair(dimm_gb: int = 256) -> list[FaultState]:
    """13 to 2, then one server stops. ``dimm_gb`` fills all 32 slots of each."""
    p = pair_plans(dimm_gb)
    have = memory_installed_gb(dimm_gb)
    have_text = f"{have:,}"
    survivor = p[2].running[0]
    moved = p[2].restarts
    left = WORKLOADS_TOTAL - survivor
    cores = survivor * CORES_PER_WORKLOAD
    free = NEW_CORES - cores
    size = f"{dimm_gb} GB"

    running = L(
        novice=(
            "Two new servers share the work, 52 programs each. Each has 32 "
            f"memory modules of {size}, {have_text} GB in all. All 104 "
            "programs together need 4,992 GB, which matters only if one "
            "server has to hold them all."
        ),
        plain=(
            "Two R9825s run 52 workloads each. Each has 32 x "
            f"{size} = {have_text} GB. All 104 workloads need 4,992 GB and "
            "416 cores."
        ),
        standard=(
            "Thirteen to two: two R9825s, 52 workloads each, 208 cores and "
            f"2,496 GB apiece. Each has {have_text} GB (32 x {size}). The "
            "test is whether one of them can take all 4,992 GB."
        ),
        technical=(
            f"13:2. 52 + 52, 208c and 2,496 GB each of 512c and {have_text} "
            f"GB ({size} DIMMs). N+1 needs 416c and 4,992 GB on one host."
        ),
        expert=f"52 + 52. Each 512c, {have_text} GB. N+1 needs 416c, 4,992 GB.",
    )
    fault = L(
        novice=(
            "The main circuit board in one server breaks and that server "
            "stops. Its 52 programs stop with it. The other 52 keep running "
            "on the second server and notice nothing."
        ),
        plain=(
            "One server's system board fails. Its 52 workloads stop. The "
            "other server's 52 keep running."
        ),
        standard=(
            "One server fails and 52 workloads stop, half of what a single "
            "server would have taken with it. The other 52 are untouched."
        ),
        technical="One host down. workloadsDown 52; 52 unaffected.",
        expert="One host down. 52 down.",
    )
    if left:
        restart_label = f"{moved} restart on the survivor; {left} do not fit"
        restart = L(
            novice=(
                "The stopped programs are started again on the second server "
                f"from their disks on shared storage. Only {moved} of the 52 "
                f"fit. The server still has {free} cores with nothing to do, "
                f"but its {have_text} GB of memory is full. {left} programs "
                "stay off."
            ),
            plain=(
                f"{moved} workloads are started again on the survivor, from "
                f"shared storage. It then runs {survivor} on {cores} cores "
                f"with {free} free, and its memory is full. {left} stay down."
            ),
            standard=(
                f"The survivor restarts {moved} and can take no more: "
                f"{survivor} workloads at 48 GB fill its {have_text} GB, "
                f"with {free} of 512 cores still free. {left} stay down, "
                "limited by memory."
            ),
            technical=(
                f"HA restarts {moved}; admission stops at {survivor} "
                f"(floor({have_text}/48)). {cores}c committed, {free}c free. "
                f"{left} down, memory-bound."
            ),
            expert=f"{moved} restarted, {left} down: memory-bound, {free}c free.",
        )
        degraded = L(
            novice=(
                f"One server runs {survivor} programs and {left} are still "
                "off, waiting for the repair. The cores were never the "
                "problem. Larger memory modules, bought beforehand, would "
                "have let every program start."
            ),
            plain=(
                f"Until the repair, {survivor} run and {left} stay down. "
                "256 GB DIMMs would have held all 104."
            ),
            standard=(
                f"The pair was sized by cores and not by memory, so the "
                f"second server covers {survivor} of 104. {left} wait for "
                "the repair. With 256 GB DIMMs all of them would be running."
            ),
            technical=(
                f"Degraded until repair: {survivor}/104. Cores sized for "
                "N+1, memory was not."
            ),
            expert=f"{survivor}/104 until repair. N+1 on cores only.",
        )
        repaired_label = f"Repaired: the last {left} workloads start"
        repaired = L(
            novice=(
                f"The broken server is mended and the {left} programs that "
                "were off are started on it. The ones restarted on the other "
                "server stay where they are. Evening out the two is a "
                "separate job, planned for a quiet time."
            ),
            plain=(
                f"The server is back and the {left} down workloads start on "
                f"it. Unplanned restarts reaches {moved + left}. Nothing "
                "moves back now."
            ),
            standard=(
                f"The repaired server starts the {left} that had nowhere to "
                f"run, bringing unplanned restarts to {moved + left}. The "
                f"split is now {survivor} and {left}; rebalancing is a "
                "separate, planned job."
            ),
            technical=(
                f"Host back; cold start of {left}. unplannedRestarts "
                f"{moved + left}. Split {survivor}/{left}, rebalance later."
            ),
            expert=f"Repaired. {left} started, split {survivor}/{left}.",
        )
    else:
        restart_label = "52 restart on the survivor: none left down"
        restart = L(
            novice=(
                "The stopped programs are started again on the second server "
                "from their disks on shared storage. All 52 fit: it now runs "
                f"104 programs on 416 of its 512 cores, using 4,992 of its "
                f"{have_text} GB of memory."
            ),
            plain=(
                "All 52 are started again on the survivor from shared "
                "storage. It runs 104 on 416 of 512 cores and 4,992 of "
                f"{have_text} GB. Nothing is down."
            ),
            standard=(
                "The survivor restarts all 52 from shared storage and holds "
                "the whole load: 416 of 512 cores and 4,992 of "
                f"{have_text} GB. These are restarts, not live moves; a "
                "failed host has nothing running to move."
            ),
            technical=(
                f"HA restarts 52. 104 on one host: 416/512c, 4,992/{have_text} "
                "GB. Down 0."
            ),
            expert=f"52 restarted. 416c, 4,992 GB. 0 down.",
        )
        degraded = L(
            novice=(
                "Everything runs on one server until the other is mended. "
                "Until then there is no spare: a second breakage would stop "
                "all 104."
            ),
            plain=(
                "All 104 run on one server until the repair. There is no "
                "spare meanwhile."
            ),
            standard=(
                "The outage is over and the protection is gone: until the "
                "repair this is 13 to 1 again, and a second fault would stop "
                "all 104."
            ),
            technical="Degraded to N until repair. Second fault = 104 down.",
            expert="N until repair.",
        )
        repaired_label = "Repaired: the spare is back"
        repaired = L(
            novice=(
                "The broken server is mended. The programs stay where they "
                "are and nothing restarts. Sharing them out between the two "
                "again is a separate job, planned for a quiet time."
            ),
            plain=(
                "The server is back. All 104 stay on the survivor; nothing "
                "restarts now. Rebalancing is planned separately."
            ),
            standard=(
                "The repaired server returns as the spare. All 104 stay on "
                "the survivor until a planned rebalance; unplanned restarts "
                "stays at 52."
            ),
            technical="Host back, empty. unplannedRestarts 52. Rebalance later.",
            expert="Repaired. No failback yet.",
        )

    text = [
        ("running", "Two servers carry 52 workloads each", running),
        ("fault", "One system board fails: 52 workloads stop", fault),
        ("restart", restart_label, restart),
        ("degraded",
         f"One server runs {survivor}, {left} are down" if left
         else "One server runs all 104, with no spare", degraded),
        ("repaired", repaired_label, repaired),
    ]
    return [
        _state(p[i], dimm_gb=dimm_gb, step=i, phase=phase, label=label,
               description=desc)
        for i, (phase, label, desc) in enumerate(text)
    ]


TRACES = {
    LONE: lambda dimm_gb: simulate_lone(),
    PAIR: simulate_pair,
}

SCENARIOS = [
    Scenario(
        id=HEALTHY,
        name="The consolidation",
        summary="Thirteen old servers hand their work to one R9825.",
    ),
    Scenario(
        id=LONE,
        name="13 to 1: the one server fails",
        summary=L(
            standard=(
                "After the old row is pulled, one board stops all 104 "
                "workloads and there is nowhere to start them."
            ),
            novice=(
                "The old servers are gone and the only new one breaks. All "
                "104 programs stop, and there is no other machine to run them."
            ),
            expert="N failure at 13:1. 104 down until repair.",
        ),
        hero_field="workloadsDown",
        hero_label="workloads down",
    ),
    Scenario(
        id=PAIR,
        name="13 to 2: one of two fails",
        summary=L(
            standard=(
                "52 workloads stop and restart on the survivor, if it has the "
                "memory for them as well as the cores."
            ),
            novice=(
                "One of two new servers breaks. Its programs start again on "
                "the other one, as long as that one has enough memory."
            ),
            expert="N+1 failover at 13:2. Memory decides.",
        ),
        hero_field="workloadsDown",
        hero_label="workloads down",
    ),
]

# --- The caption shown above a fault trace ---------------------------------

CAPTION_TITLE = L(
    standard="A fault after the old row is gone",
    novice="What happens if the brand new server breaks?",
    expert="Post-consolidation host failure",
)

CAPTION = L(
    standard=(
        "Assumed: the workloads' disks are on shared storage, so another "
        "server can start them. With local disks the survivor could start "
        "none. Each workload takes 48 GB (an illustrative 384 GB an old server "
        "over 8), so all 104 take 4,992 GB: more than 32 slots of 128 GB "
        "(4,096 GB) and less than 32 of 256 GB (8,192 GB). No memory "
        "overcommit or hypervisor reserve is counted. Hours and watts are "
        "illustrative, and a failed host's workloads are restarted, not "
        "moved live."
    ),
    novice=(
        "Two things are assumed. The programs' files are kept on a separate "
        "storage box that any server can read; if they were on disks inside "
        "the broken server, no other machine could start them. And each "
        "program needs 48 GB of memory, a made-up but ordinary figure, so all "
        "104 need 4,992 GB. The times and power figures are examples. A "
        "program on a broken server has to be started again from the "
        "beginning."
    ),
    expert=(
        "Assumes shared storage (local disks: nothing restarts), 48 GB per "
        "workload, 4,992 GB total vs 4,096 (32 x 128) or 8,192 (32 x 256), no "
        "overcommit or reserve. Illustrative hours and watts. Cold restarts."
    ),
)
