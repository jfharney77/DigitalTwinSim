"""Pure packing engine for the PowerEdge R570.

``simulate(scenario)`` returns the deterministic trace of a fleet of
workloads being placed onto R570s, one workload per step, and then of a power
feed being lost. Same purity rule as every other twin in this repo: no
FastAPI, no IO, no timers, no randomness. The frontend owns the playback
clock; each ``PackState`` is plain data.

The method is illustrative first-fit decreasing, not a buyer's sizing tool:

1. Each workload's *dominant share* is the largest of its vCPUs over the
   server's cores, its memory over the server's memory ceiling, and its
   accelerators over the server's accelerator positions.
2. Workloads are sorted by dominant share, largest first (ties by name).
3. Each is placed on the first open server, in the order the servers were
   opened, on which it fits in all four resources: cores, memory,
   accelerator positions and watts.
4. If it fits on none, a new server is opened, and ``opened_by`` records the
   resource that refused it on the most recently opened server. When more
   than one resource refused, the one with the largest shortfall as a
   fraction of the server's limit is named (ties in the order cores, memory,
   accelerators, power). The first server is opened by ``first``.

The watt limit is the rating of one supply. With one supply that is all
there is; with a redundant pair it is what must still be enough after one
fails. So a 1+0 and a 1+1 build of the same rating pack identically, and
differ only in the last two steps, when feed A is lost and PSU 1 goes dark in
every server.

Counters are computed from the placement on every step, never typed in. Two
ledgers close exactly: cores bought = used + stranded + open, and the same
for memory. Free capacity on a server is *stranded* once no workload still
waiting could use it, and *open* until then.

Losing a server is checked by ``survive_one``: each server in turn is taken
away and its workloads are placed, by the same first fit, on the others. With
``spare_policy="n+1"`` one empty server is added to the packed fleet whenever
some loss would otherwise leave a workload with nowhere to go. It is a check
of capacity only. A dead server's workloads are restarted, not migrated, and
the trace says nothing about how long that takes. First fit is not optimal, so
a "no room" answer means this method found none.
"""

from __future__ import annotations

from fractions import Fraction

from .leveling import L
from .models import (
    Move,
    OpenedBy,
    Outcome,
    PackState,
    Scenario,
    ServerLoss,
    ServerState,
    Workload,
)
from .presets import DEFAULT_SCENARIO, PROCESSORS, scenario_id

DIMMS = ["dimm-a", "dimm-b"]
ACCELS = ["accel-1", "accel-2", "accel-3"]
FANS = [f"fan-{i}" for i in range(1, 7)]
#: Everything in the chassis that has power whenever the server does, apart
#: from the supplies and the accelerator positions.
ALWAYS_ON = ["drive-bay", *FANS, "cpu", *DIMMS, "hpm-rear", "pib", "ocp-nic", "boss", "dc-scm"]

#: The order ties between refusing resources are broken in.
RESOURCES: tuple[OpenedBy, ...] = ("cores", "memory", "accelerators", "power")

D_FLEET = L(
    novice=(
        "Nothing has been bought yet. On one side is a list of jobs, called "
        "workloads, that need somewhere to run. Each one asks for four "
        "things: processor cores, memory, sometimes an accelerator card, and "
        "electrical power. On the other side is the server, which can offer "
        "only so much of each. The list is sorted so the most demanding "
        "workloads go first. Every server is identical, and the next steps "
        "add servers only when the open ones cannot take the next workload."
    ),
    standard=(
        "No server is open. The fleet is listed and sorted by dominant share: "
        "for each workload, the largest of its vCPUs over the server's cores, "
        "its memory over the server's memory ceiling, and its accelerators "
        "over the three positions. The largest goes first. Every server "
        "offers the same four limits, shown in the inputs panel, and a new "
        "one opens only when no open server can take the next workload."
    ),
    expert="No servers. Fleet sorted by dominant share, descending. First-fit follows.",
)

D_FIRST = L(
    novice=(
        "The first workload needs a server, so the first server is opened. "
        "Nothing ran out; there was simply nowhere to put it. From here on, "
        "watch the bars on each server tile fill up. The bar that reaches "
        "the end first is the one that decides when the next server has to "
        "be bought."
    ),
    standard=(
        "The first workload opens the first server. Nothing forced it, so it "
        "is recorded as opened by nothing but being first. Each tile carries "
        "a bar per resource; the bar that fills first is the one that will "
        "open the next server."
    ),
    expert="First workload opens server 1 (opened by: first).",
)

D_FIT = L(
    novice=(
        "This workload fits on a server that is already open, so nothing new "
        "is bought. It went to the earliest-opened server that still had "
        "room for everything it asks for: its cores, its memory, any "
        "accelerator card it needs, and its power."
    ),
    standard=(
        "The workload fits on an open server, the first one in opening order "
        "with room in all four resources, and no server is added. The tile's "
        "bars and the ledgers move by exactly what the workload asked for."
    ),
    expert="Fits an open server (first fit). No server added.",
)

D_OPEN_CORES = L(
    novice=(
        "A new server had to be opened, and the reason is processor cores. "
        "The newest server did not have enough free cores for this workload, "
        "and neither did any older one. Look at the memory bar on the server "
        "that was just left behind: the memory that is still empty there is "
        "paid for and may never be used by this fleet."
    ),
    standard=(
        "No open server can take this workload, and on the most recently "
        "opened one the resource that refused it is cores. A new server "
        "opens, recorded as opened by cores. Whatever memory is left on the "
        "servers behind it is counted as stranded once nothing still waiting "
        "could use it."
    ),
    expert="No fit. Latest server refused on cores. New server, opened by cores.",
)

D_OPEN_MEMORY = L(
    novice=(
        "A new server had to be opened, and the reason is memory. The newest "
        "server has no room left in its memory for this workload, and "
        "neither does any older one. Look at the cores bar on the server "
        "that was just left behind: a large part of the processor is free, "
        "and it stays free, because every workload still waiting needs "
        "memory that server does not have."
    ),
    standard=(
        "No open server can take this workload, and on the most recently "
        "opened one the resource that refused it is memory. A new server "
        "opens, recorded as opened by memory. The cores left on the servers "
        "behind it are counted as stranded once nothing still waiting could "
        "use them: bought, powered, and idle."
    ),
    expert="No fit. Latest server refused on memory. New server, opened by memory.",
)

D_OPEN_ACCEL = L(
    novice=(
        "A new server had to be opened, and the reason is accelerator "
        "positions. An R570 has room for three large accelerator cards and "
        "no more. The newest server's three positions are taken, so this "
        "workload, which needs a card of its own, starts another server "
        "even though that one still has cores and memory to spare."
    ),
    standard=(
        "No open server can take this workload, and on the most recently "
        "opened one the resource that refused it by the widest margin is "
        "accelerator positions: all three double-wide positions are in use. "
        "A new server opens, recorded as opened by accelerators."
    ),
    expert="No fit. Latest server out of double-wide positions. New server, opened by accelerators.",
)

D_OPEN_POWER = L(
    novice=(
        "A new server had to be opened, and the reason is electrical power. "
        "The newest server still has free cores, free memory and an empty "
        "accelerator position, but adding this workload would ask its power "
        "supply for more watts than the supply is rated to deliver. So the "
        "workload starts another server. The wattages of the workloads are "
        "illustrative; the supply's rating is Dell's."
    ),
    standard=(
        "No open server can take this workload, and on the most recently "
        "opened one the resource that refused it is the power budget: its "
        "draw plus this workload's would exceed the rating of one supply. "
        "A new server opens, recorded as opened by power, with cores, memory "
        "and accelerator positions left behind. Workload wattages are "
        "illustrative; the supply rating is Dell's."
    ),
    expert="No fit. Latest server refused on watts (one supply's rating). New server, opened by power.",
)

D_UNPLACEABLE = L(
    novice=(
        "This workload does not fit on an R570 of this build at all, not "
        "even an empty one. It asks for more of something than one server "
        "can offer. Buying more servers does not help; a different build "
        "would. It is counted as unplaceable and no server is opened for it."
    ),
    standard=(
        "The workload exceeds an empty server of this build in at least one "
        "resource, so no number of servers places it. It is counted as "
        "unplaceable and nothing is opened."
    ),
    expert="Exceeds an empty server. Counted unplaceable; nothing opened.",
)

D_PACKED = L(
    novice=(
        "Every workload has a home. Now count what was bought and not used. "
        "The counters show how many servers were opened and which resource "
        "opened most of them: that resource is the binding constraint, the "
        "one this fleet runs out of first on this processor. They also show "
        "the cores and the memory that are left over on servers and that "
        "nothing in this fleet can use. Change the processor in the inputs "
        "panel and the binding constraint can change with it."
    ),
    standard=(
        "The fleet is placed. Nothing is waiting, so every free core and "
        "every free gigabyte is now stranded, and the two ledgers show how "
        "much. The resource that opened the most servers is the binding "
        "constraint for this fleet on this processor. The table under the "
        "rack runs the same fleet on each processor choice: the core type "
        "sets the memory ceiling, so it also sets which resource binds."
    ),
    expert="Packed. All free capacity is stranded. Binding constraint is the modal opened-by.",
)

D_FAULT_SINGLE = L(
    novice=(
        "One of the building's two power feeds is lost, the one that PSU 1 "
        "in every server is plugged into. These servers were bought the way "
        "Dell's US store configures them by default, with a single power "
        "supply. The second bay holds a blank plate. There is nothing to "
        "take over, so every server loses power at the same moment."
    ),
    standard=(
        "Feed A is lost, and with it PSU 1 in every server. This build is "
        "the 1+0 arrangement: one supply, and a blank in the second bay. "
        "No supply remains, so every server goes dark together and every "
        "workload placed on them goes offline."
    ),
    expert="Feed A lost. 1+0: no second supply. All servers dark.",
)

D_FAULT_REDUNDANT = L(
    novice=(
        "One of the building's two power feeds is lost, the one that PSU 1 "
        "in every server is plugged into. These servers were bought with "
        "two power supplies, each plugged into a different feed. PSU 2 was "
        "sharing the load a moment ago and now carries all of it. The "
        "packing kept every server's draw within what one supply can "
        "deliver, so nothing is switched off."
    ),
    standard=(
        "Feed A is lost, and with it PSU 1 in every server. This build is "
        "the 1+1 arrangement, with each supply on its own feed. PSU 2 takes "
        "the whole load, which the packing held at or under one supply's "
        "rating on every server for exactly this moment. No server goes "
        "dark and no workload goes offline."
    ),
    expert="Feed A lost. 1+1: PSU 2 carries each server, draw within one rating. Nothing offline.",
)

D_OUT_DARK = L(
    novice=(
        "The result: every server is off and every workload is offline, "
        "until the feed comes back. Nothing was wrong with any server. A "
        "second power supply in each one, on the other feed, would have "
        "kept them all running. That choice is made when the server is "
        "ordered, and the default is the single supply."
    ),
    standard=(
        "Outcome: every server is dark and every workload is offline until "
        "the feed returns. The servers are healthy. The same fleet on the "
        "same number of servers with a second supply each would have lost "
        "nothing, and the default configuration does not include it."
    ),
    expert="Outcome: all dark, all workloads offline. 1+1 would have held.",
)

D_OUT_UP = L(
    novice=(
        "The result: every server is still running and no workload noticed. "
        "Each server is now on one power supply with no spare, so a second "
        "failure would switch it off. The failed feed should be restored "
        "before that can happen. Dell's manual allows one supply at a time "
        "to be replaced while such a server runs."
    ),
    standard=(
        "Outcome: every server is up and no workload is offline. Each now "
        "runs on one supply with no redundancy left until feed A returns. "
        "Dell's manual allows one supply at a time to be replaced while a "
        "redundant system is powered on."
    ),
    expert="Outcome: all up on PSU 2, no redundancy until feed A returns.",
)

D_PACKED_SPARE = L(
    novice=(
        "Every workload has a home, and one more server has been bought and "
        "left empty. It is the spare. If any one server stops working, the "
        "workloads it was running can be started again on the others, using "
        "the spare and whatever room was left over. The price is a whole "
        "server that does nothing on a good day, so its cores and memory show "
        "up in the counters as stranded. This checks that there is room, not "
        "how long a restart takes."
    ),
    standard=(
        "The fleet is placed and one empty server is added, because without "
        "it the loss of some server would leave workloads with nowhere to go. "
        "The spare's cores and memory count as stranded: they were bought to "
        "be empty. Fail any server to see where its workloads can restart. "
        "This is a capacity check, not a downtime figure."
    ),
    expert="Packed, plus one empty N+1 spare (counted stranded). Capacity check only.",
)

D_PACKED_SLACK = L(
    novice=(
        "Every workload has a home, and no extra server is needed. The room "
        "already left over on these servers is enough to restart the "
        "workloads of any one of them if it stops working. You can fail a "
        "server to see where each workload would go."
    ),
    standard=(
        "The fleet is placed. The free capacity already on these servers can "
        "take the workloads of any one of them, so the N+1 policy adds no "
        "spare. This is a capacity check, not a downtime figure."
    ),
    expert="Packed. Existing slack covers any single loss; no spare added.",
)

D_LOSS_NOTE = L(
    novice=(
        "Pretend one server has stopped working. Its workloads can only be "
        "started again if another server has room for them. The list in red "
        "shows those that have nowhere to go. The method tries servers in "
        "order and takes the first with room, so a cleverer arrangement might "
        "sometimes fit more. It says whether there is room, not how long the "
        "workloads are down."
    ),
    standard=(
        "Click a server to fail it. Its workloads are restarted, largest "
        "first, on the first other server with room; any left over are listed "
        "in red. First fit is not optimal, so red means this method cannot "
        "place them. It checks capacity, not downtime."
    ),
    expert="Fail a server: first-fit re-placement. Red = unplaced by this method. Capacity, not downtime.",
)

_OPEN_DESC = {
    "first": D_FIRST,
    "cores": D_OPEN_CORES,
    "memory": D_OPEN_MEMORY,
    "accelerators": D_OPEN_ACCEL,
    "power": D_OPEN_POWER,
}

_RAN_OUT = {
    "cores": "cores ran out first",
    "memory": "memory ran out first",
    "accelerators": "accelerator positions ran out first",
    "power": "the power budget ran out first",
}


# --- Limits ------------------------------------------------------------------


def core_limit(scenario: Scenario) -> int:
    """vCPUs one server offers: its cores times the overcommit."""
    return scenario.processor.cores * scenario.overcommit_percent // 100


def memory_limit(scenario: Scenario) -> int:
    """The core type's ceiling, less whatever is reserved for the host."""
    return scenario.processor.memory_ceiling_gb - scenario.host_reserve_gb


def watt_limit(scenario: Scenario) -> int:
    """One supply's rating: all a 1+0 build has, and what a 1+1 build must
    fit inside to survive losing a supply."""
    return scenario.power.rated_watts


# --- The fleet -----------------------------------------------------------------


def expand(scenario: Scenario) -> list[Workload]:
    """The fleet's groups as individual, named workloads."""
    return [
        Workload(
            name=f"{g.kind}-{i:02d}", kind=g.kind, vcpus=g.vcpus,
            memory_gb=g.memory_gb, accelerators=g.accelerators, watts=g.watts,
        )
        for g in scenario.fleet.groups
        for i in range(1, g.count + 1)
    ]


def dominant_share(w: Workload, scenario: Scenario) -> Fraction:
    """The largest fraction of one server this workload takes, over cores,
    memory and accelerator positions."""
    shares = [
        Fraction(w.vcpus, core_limit(scenario)),
        Fraction(w.memory_gb, memory_limit(scenario)),
    ]
    if scenario.accelerator_slots:
        shares.append(Fraction(w.accelerators, scenario.accelerator_slots))
    elif w.accelerators:
        shares.append(Fraction(2))  # needs a position the build does not have
    return max(shares)


def packing_order(scenario: Scenario) -> list[Workload]:
    """Largest dominant share first; ties by name, so the order is total."""
    return sorted(expand(scenario), key=lambda w: (-dominant_share(w, scenario), w.name))


# --- One server, as plain numbers ---------------------------------------------


class _Server:
    """Mutable bookkeeping for one server while the trace is built."""

    def __init__(self, index: int, opened_by: OpenedBy, scenario: Scenario):
        self.index = index
        self.opened_by = opened_by
        self.placed: list[Workload] = []
        self.workloads = 0
        self.cores = 0
        self.memory = 0
        self.accels = 0
        self.watts = scenario.base_watts

    def free(self, scenario: Scenario) -> dict[str, int]:
        return {
            "cores": core_limit(scenario) - self.cores,
            "memory": memory_limit(scenario) - self.memory,
            "accelerators": scenario.accelerator_slots - self.accels,
            "power": watt_limit(scenario) - self.watts,
        }

    def add(self, w: Workload) -> None:
        self.placed.append(w)
        self.workloads += 1
        self.cores += w.vcpus
        self.memory += w.memory_gb
        self.accels += w.accelerators
        self.watts += w.watts


def _needs(w: Workload) -> dict[str, int]:
    return {"cores": w.vcpus, "memory": w.memory_gb, "accelerators": w.accelerators, "power": w.watts}


def _limits(scenario: Scenario) -> dict[str, int]:
    return {
        "cores": core_limit(scenario),
        "memory": memory_limit(scenario),
        "accelerators": scenario.accelerator_slots,
        "power": watt_limit(scenario),
    }


def refusing(w: Workload, free: dict[str, int]) -> list[OpenedBy]:
    """The resources in which ``w`` does not fit, given what is free."""
    needs = _needs(w)
    return [r for r in RESOURCES if needs[r] > free[r]]


def fits(w: Workload, free: dict[str, int]) -> bool:
    return not refusing(w, free)


def binding_resource(w: Workload, free: dict[str, int], limits: dict[str, int]) -> OpenedBy:
    """Of the resources that refuse ``w``, the one with the largest shortfall
    as a fraction of the server's limit; ties in ``RESOURCES`` order."""
    needs = _needs(w)
    refused = refusing(w, free)
    assert refused, "binding_resource asked about a workload that fits"

    def shortfall(r: str) -> Fraction:
        return Fraction(needs[r] - free[r], max(limits[r], 1))

    return max(refused, key=lambda r: (shortfall(r), -RESOURCES.index(r)))


def _empty_free(scenario: Scenario) -> dict[str, int]:
    free = _limits(scenario)
    free["power"] -= scenario.base_watts
    return free


# --- Placing, and losing a server ---------------------------------------------


def _first_fit(w: Workload, servers: list[_Server], scenario: Scenario) -> _Server | None:
    """The first of ``servers``, in order, with room for ``w``."""
    return next((s for s in servers if fits(w, s.free(scenario))), None)


def _place(
    w: Workload, servers: list[_Server], scenario: Scenario
) -> tuple[_Server, OpenedBy | None]:
    """Place a workload that fits an empty server, opening one (appended to
    ``servers``) if none open can take it. Returns the server and, for a new
    one, what opened it."""
    opened: OpenedBy | None = None
    target = _first_fit(w, servers, scenario)
    if target is None:
        opened = (
            binding_resource(w, servers[-1].free(scenario), _limits(scenario))
            if servers else "first"
        )
        target = _Server(len(servers) + 1, opened, scenario)
        servers.append(target)
    target.add(w)
    return target, opened


def packed_placement(scenario: Scenario) -> list[list[Workload]]:
    """The workloads on each server after first fit, with no spare."""
    servers: list[_Server] = []
    for w in packing_order(scenario):
        if fits(w, _empty_free(scenario)):
            _place(w, servers, scenario)
    return [s.placed for s in servers]


def survive_one(scenario: Scenario, placement: list[list[Workload]]) -> list[ServerLoss]:
    """Take away each server in turn and first-fit its workloads, largest
    dominant share first, onto the others. ``placement`` is not changed."""
    losses: list[ServerLoss] = []
    for lost, victims in enumerate(placement):
        others: list[_Server] = []
        for i, held in enumerate(placement):
            if i == lost:
                continue
            server = _Server(i + 1, "first", scenario)
            for w in held:
                server.add(w)
            others.append(server)
        moved: list[Move] = []
        homeless: list[Workload] = []
        for w in sorted(victims, key=lambda w: (-dominant_share(w, scenario), w.name)):
            target = _first_fit(w, others, scenario)
            if target is None:
                homeless.append(w)
            else:
                target.add(w)
                moved.append(Move(name=w.name, to_server=target.index))
        losses.append(ServerLoss(server=lost + 1, moved=moved, homeless=homeless))
    return losses


def n_plus_one(scenario: Scenario) -> int:
    """The fewest servers, under first fit, at which every single loss
    re-places in full. That is the packed count if the slack already there is
    enough, and otherwise one more: an empty server can take everything any
    one of the others held."""
    placement = packed_placement(scenario)
    if all(not loss.homeless for loss in survive_one(scenario, placement)):
        return len(placement)
    return len(placement) + 1


def fleet_placement(scenario: Scenario) -> list[list[Workload]]:
    """The packed fleet the scenario's policy buys: with the spare, if the
    policy asks for one and it is needed."""
    placement = packed_placement(scenario)
    if scenario.spare_policy == "n+1" and n_plus_one(scenario) > len(placement):
        placement.append([])
    return placement


def losses(scenario: Scenario) -> list[ServerLoss]:
    return survive_one(scenario, fleet_placement(scenario))


# --- States ------------------------------------------------------------------


def _lit(server: _Server | None, scenario: Scenario, psus_live: int) -> list[str]:
    """The regions in use on ``server``: what has power, and the accelerator
    positions that are filled."""
    if server is None or psus_live == 0:
        return []
    psus = ["psu-1", "psu-2"][: scenario.power.supplies]
    if psus_live < scenario.power.supplies:
        psus = ["psu-2"]
    return [*ALWAYS_ON, *ACCELS[: server.accels], *psus]


def _snapshot(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    scenario: Scenario,
    servers: list[_Server],
    remaining: list[Workload],
    placed: int,
    unplaceable: int,
    total: int,
    cycle_cost: int,
    focus: _Server | None = None,
    workload: Workload | None = None,
    opened_by: OpenedBy | None = None,
    psus_live: int | None = None,
) -> PackState:
    live = scenario.power.supplies if psus_live is None else psus_live
    powered = live > 0
    limits = _limits(scenario)
    states: list[ServerState] = []
    stranded_cores = stranded_memory = open_cores = open_memory = 0
    over = 0
    for s in servers:
        free = s.free(scenario)
        closed = not any(fits(w, free) for w in remaining)
        if closed:
            # max(): an over-filled server (which the hero counter exists to
            # catch) has no free capacity, not a negative amount of it.
            stranded_cores += max(free["cores"], 0)
            stranded_memory += max(free["memory"], 0)
        else:
            open_cores += free["cores"]
            open_memory += free["memory"]
        if min(free.values()) < 0:
            over += 1
        states.append(
            ServerState(
                index=s.index, opened_by=s.opened_by, workloads=s.workloads,
                used_cores=s.cores, core_limit=limits["cores"],
                used_memory_gb=s.memory, memory_limit_gb=limits["memory"],
                used_accelerators=s.accels, accelerator_limit=limits["accelerators"],
                used_watts=s.watts, watt_limit=limits["power"],
                psus_fitted=scenario.power.supplies, psus_live=live,
                powered=powered, closed=closed,
            )
        )
    n = len(servers)
    used_cores = sum(s.cores for s in servers)
    used_memory = sum(s.memory for s in servers)
    by = {r: sum(1 for s in servers if s.opened_by == r) for r in ("first", *RESOURCES)}
    return PackState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=_lit(focus, scenario, live),
        workload=workload,
        target_server=focus.index if (focus and workload) else None,
        opened_by=opened_by,
        servers=states,
        server_count=n,
        workloads_total=total,
        workloads_placed=placed,
        workloads_unplaceable=unplaceable,
        workloads_remaining=len(remaining),
        bought_cores=n * limits["cores"],
        used_cores=used_cores,
        stranded_cores=stranded_cores,
        open_cores=open_cores,
        bought_memory_gb=n * limits["memory"],
        used_memory_gb=used_memory,
        stranded_memory_gb=stranded_memory,
        open_memory_gb=open_memory,
        used_accelerators=sum(s.accels for s in servers),
        bought_accelerator_slots=n * limits["accelerators"],
        fleet_watts=sum(s.watts for s in servers) if powered else 0,
        opened_first=by["first"],
        opened_by_cores=by["cores"],
        opened_by_memory=by["memory"],
        opened_by_accelerators=by["accelerators"],
        opened_by_power=by["power"],
        opened_as_spare=(
            sum(1 for s in servers if s.opened_by == "spare")
            if scenario.spare_policy == "n+1" else None
        ),
        servers_over_limit=over,
        servers_dark=0 if powered else n,
        workloads_offline=0 if powered else placed,
        cycle_cost=cycle_cost,
    )


def simulate(scenario: Scenario = DEFAULT_SCENARIO) -> list[PackState]:
    """The fleet packed onto R570s, then feed A lost, as pure data."""
    order = packing_order(scenario)
    total = len(order)
    servers: list[_Server] = []
    placed = unplaceable = 0
    common = dict(scenario=scenario, servers=servers, total=total)

    trace = [
        _snapshot(
            step=0, phase="fleet", label="The fleet, and no servers yet",
            description=D_FLEET, remaining=order, placed=0, unplaceable=0,
            cycle_cost=2, **common,
        )
    ]

    for i, w in enumerate(order):
        remaining = order[i + 1:]
        opened: OpenedBy | None = None
        target: _Server | None = None
        if not fits(w, _empty_free(scenario)):
            unplaceable += 1
            label = f"{w.name} fits no R570 of this build"
            description = D_UNPLACEABLE
            cost = 2
        else:
            target, opened = _place(w, servers, scenario)
            if opened == "first":
                label = f"{w.name} opens server 1"
                description = D_FIRST
                cost = 3
            elif opened is not None:
                label = f"{w.name} opens server {target.index}: {_RAN_OUT[opened]}"
                description = _OPEN_DESC[opened]
                cost = 3
            else:
                label = f"{w.name} fits on server {target.index}"
                description = D_FIT
                cost = 1
            placed += 1
        trace.append(
            _snapshot(
                step=len(trace), phase="pack", label=label, description=description,
                remaining=remaining, placed=placed, unplaceable=unplaceable,
                cycle_cost=cost, focus=target, workload=w, opened_by=opened, **common,
            )
        )

    done = dict(remaining=[], placed=placed, unplaceable=unplaceable, **common)
    fullest = max(servers, key=lambda s: (s.accels, -s.index), default=None)
    packed_label = f"Packed: {len(servers)} server{'' if len(servers) == 1 else 's'}"
    packed_description = D_PACKED
    spare: OpenedBy | None = None
    if scenario.spare_policy == "n+1" and servers:
        if n_plus_one(scenario) > len(servers):
            spare = "spare"
            servers.append(_Server(len(servers) + 1, spare, scenario))
            packed_label = f"Packed: {len(servers)} servers, one of them an empty spare"
            packed_description = D_PACKED_SPARE
        else:
            packed_label += ", and any one can be lost"
            packed_description = D_PACKED_SLACK
    n = len(servers)
    trace.append(
        _snapshot(
            step=len(trace), phase="packed", label=packed_label,
            description=packed_description, cycle_cost=3, focus=fullest,
            opened_by=spare, **done,
        )
    )
    redundant = scenario.power.supplies > 1
    after = scenario.power.supplies - 1
    trace.append(
        _snapshot(
            step=len(trace), phase="fault",
            label="Feed A is lost: PSU 1 goes dark in every server",
            description=D_FAULT_REDUNDANT if redundant else D_FAULT_SINGLE,
            cycle_cost=5, focus=fullest, psus_live=after, **done,
        )
    )
    trace.append(
        _snapshot(
            step=len(trace), phase="outcome",
            label=(
                "Every server is still running, on one supply" if redundant
                else "Every server is dark"
            ),
            description=D_OUT_UP if redundant else D_OUT_DARK,
            cycle_cost=2, focus=fullest, psus_live=after, **done,
        )
    )
    return trace


# --- Summaries ---------------------------------------------------------------


def outcome(scenario: Scenario, trace: list[PackState] | None = None) -> Outcome:
    """What a scenario ends with, read off its trace."""
    trace = simulate(scenario) if trace is None else trace
    packed = next(s for s in trace if s.phase == "packed")
    last = trace[-1]
    counts = {
        "cores": packed.opened_by_cores,
        "memory": packed.opened_by_memory,
        "accelerators": packed.opened_by_accelerators,
        "power": packed.opened_by_power,
    }
    binding = max(RESOURCES, key=lambda r: (counts[r], -RESOURCES.index(r)))
    worst = max((len(loss.homeless) for loss in losses(scenario)), default=0)
    bound, bound_by = volume_bound(scenario)
    return Outcome(
        scenario_id=scenario.id,
        processor_id=scenario.processor.id,
        processor_name=scenario.processor.name,
        cores=scenario.processor.cores,
        memory_ceiling_gb=scenario.processor.memory_ceiling_gb,
        server_count=packed.server_count,
        binding=binding if counts[binding] else None,
        stranded_cores=packed.stranded_cores,
        stranded_memory_gb=packed.stranded_memory_gb,
        workloads_unplaceable=packed.workloads_unplaceable,
        workloads_offline=last.workloads_offline,
        homeless_on_worst_loss=worst,
        servers_for_n_plus_one=n_plus_one(scenario),
        volume_bound=bound,
        volume_bound_by=bound_by,
    )


def volume_bound(scenario: Scenario) -> tuple[int, OpenedBy | None]:
    """The fewest servers the fleet's totals alone would need, and the
    resource that sets it.

    For each resource, the total the placeable workloads ask for is divided by
    what one empty server offers (for watts, one supply's rating less the
    empty server's draw) and rounded up; the bound is the largest of the
    four. No packing by any method can use fewer servers. It can need more,
    because a workload cannot be split across two: that gap is indivisibility,
    not a fault of first fit. Ties name the first resource in ``RESOURCES``.
    """
    offered = _empty_free(scenario)
    placeable = [w for w in expand(scenario) if fits(w, offered)]
    best, by = 0, None
    for r in RESOURCES:
        total = sum(_needs(w)[r] for w in placeable)
        if total <= 0:
            continue
        need = -(-total // offered[r])
        if need > best:
            best, by = need, r
    return best, by


def comparison(scenario: Scenario) -> list[Outcome]:
    """The same fleet and power arrangement on every processor choice."""
    return [
        outcome(scenario.model_copy(update={
            "id": scenario_id(
                scenario.fleet.id, p.id, scenario.power.id, scenario.spare_policy
            ),
            "processor": p,
        }))
        for p in PROCESSORS.values()
    ]
