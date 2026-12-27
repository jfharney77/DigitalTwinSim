"""Pure consolidation engine for the PowerEdge R9825.

``simulate()`` returns the deterministic trace of one R9825 taking over the
work of thirteen older servers. Same purity rule as every other twin in this
repo: no FastAPI, no IO, no timers, no randomness. The frontend owns the
playback clock; each ``ConsolidateState`` is plain data. ``cycle_cost`` marks
the long stage (moving twelve servers' workloads) so the UI dwells on it.

Every counter in a state is computed from a small per-step plan: how many
workloads each old server holds, which old servers are powered, how many have
been pulled from the rack, how many workloads the new server holds, and what
state the new server is in. Nothing is typed in twice. That makes the hero
counter, ``workloads_stranded``, a real check: it counts workloads on a
server that is off plus any that the two sides do not account for, and it
would be non-zero if the plan ever powered a server down early.

What is sourced and what is not. Dell's product page gives the R9825 two
processors of up to 256 cores and a 3U chassis. Dell's press release claims
13-to-1 consolidation for the generation; the baseline build is unpublished.
The old row's build (32 cores, eight four-core workloads, 400 W), every
wattage, every hour, and the order of the project are this twin's and
illustrative. The twin counts one new core as one old core.
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L
from .models import Arithmetic, ConsolidateState

# --- The arithmetic -------------------------------------------------------

OLD_SERVERS = 13            # Dell's ratio, taken literally
OLD_CORES_EACH = 32         # illustrative: two 16-core processors
OLD_RU_EACH = 2
WORKLOADS_PER_OLD = 8       # illustrative
CORES_PER_WORKLOAD = 4      # illustrative; 8 x 4 fills an old server
NEW_CORES = 512             # Dell: two processors, up to 256 cores each
NEW_RU = 3                  # Dell
#: The densest two-socket build of the old generation: two 28-core parts.
DENSE_OLD_CORES_EACH = 56

WORKLOADS_TOTAL = OLD_SERVERS * WORKLOADS_PER_OLD  # 104

# Illustrative watts.
OLD_LOADED_W = 400
OLD_IDLE_W = 250
NEW_STANDBY_W = 15
NEW_IDLE_W = 600
NEW_W_PER_CORE = 3
#: The largest supply Dell lists; a redundant pair must carry the load on one.
PSU_MAX_W = 3200

OLD = [f"old-s{i:02d}" for i in range(1, OLD_SERVERS + 1)]
FANS = [f"fan-{i}" for i in range(1, 6)]
CPUS = ["cpu-1", "cpu-2"]
DIMMS = ["dimm-1a", "dimm-1b", "dimm-2a", "dimm-2b"]
PSUS = ["psu-1", "psu-2"]
RISERS = ["riser-1", "riser-2"]
NEW_SERVER = ["e3s-bay", *FANS, *CPUS, *DIMMS, *RISERS, "idrac", *PSUS]


def servers_that_fit(new_cores: int, old_cores_each: int) -> int:
    """How many old servers' cores fit in the new server, counting a new
    core as worth exactly one old core."""
    return new_cores // old_cores_each


def arithmetic() -> Arithmetic:
    """The sums the trace rests on, as data for the UI and the tests."""
    old_cores = OLD_SERVERS * OLD_CORES_EACH
    old_ru = OLD_SERVERS * OLD_RU_EACH
    return Arithmetic(
        old_servers=OLD_SERVERS,
        old_cores_each=OLD_CORES_EACH,
        old_rack_units_each=OLD_RU_EACH,
        old_cores_total=old_cores,
        old_rack_units_total=old_ru,
        new_cores=NEW_CORES,
        new_rack_units=NEW_RU,
        core_headroom=NEW_CORES - old_cores,
        rack_units_freed=old_ru - NEW_RU,
        fit_by_cores_this_build=servers_that_fit(NEW_CORES, OLD_CORES_EACH),
        fit_by_cores_dense_build=servers_that_fit(NEW_CORES, DENSE_OLD_CORES_EACH),
        dense_build_cores_each=DENSE_OLD_CORES_EACH,
    )


# --- The per-step plan and the ledger computed from it --------------------


class Plan(NamedTuple):
    """Where things are at one step. Everything else is derived."""

    on_old: tuple[int, ...]    # workloads held by each old server
    powered: tuple[bool, ...]  # which old servers have power
    pulled: int                # old servers removed from the rack
    on_new: int                # workloads held by the R9825
    new_stage: str             # "absent" | "racked" | "standby" | "online"


def stranded(plan: Plan, total: int = WORKLOADS_TOTAL) -> int:
    """Workloads nobody is running: those on a powered-off old server, plus
    any the two sides together do not account for. The hero counter."""
    on_dark = sum(n for n, up in zip(plan.on_old, plan.powered) if not up)
    unaccounted = total - sum(plan.on_old) - plan.on_new
    return on_dark + abs(unaccounted)


def retired(plan: Plan) -> int:
    """Old servers that are both empty and off. A drained server still
    drawing power is not retired, and neither is a dark one holding work."""
    return sum(1 for n, up in zip(plan.on_old, plan.powered) if n == 0 and not up)


def old_watts(plan: Plan) -> int:
    return sum(
        (OLD_LOADED_W if n > 0 else OLD_IDLE_W) if up else 0
        for n, up in zip(plan.on_old, plan.powered)
    )


def new_watts(plan: Plan) -> int:
    if plan.new_stage == "standby":
        return NEW_STANDBY_W
    if plan.new_stage == "online":
        return NEW_IDLE_W + NEW_W_PER_CORE * plan.on_new * CORES_PER_WORKLOAD
    return 0


def rack_units(plan: Plan) -> int:
    new = 0 if plan.new_stage == "absent" else NEW_RU
    return OLD_RU_EACH * (OLD_SERVERS - plan.pulled) + new


def _state(plan: Plan, **fields) -> ConsolidateState:
    running_on_old = sum(n for n, up in zip(plan.on_old, plan.powered) if up)
    ow, nw = old_watts(plan), new_watts(plan)
    return ConsolidateState(
        workloads_total=WORKLOADS_TOTAL,
        workloads_on_old=running_on_old,
        workloads_on_new=plan.on_new,
        old_per_server=list(plan.on_old),
        old_powered_per_server=list(plan.powered),
        workloads_stranded=stranded(plan),
        planned_restarts=plan.on_new,
        old_servers_powered=sum(plan.powered),
        old_servers_retired=retired(plan),
        cores_online_new=NEW_CORES if plan.new_stage == "online" else 0,
        cores_committed_new=plan.on_new * CORES_PER_WORKLOAD,
        old_watts=ow,
        new_watts=nw,
        total_watts=ow + nw,
        rack_units_occupied=rack_units(plan),
        **fields,
    )


_FULL = (WORKLOADS_PER_OLD,) * OLD_SERVERS
_EMPTY = (0,) * OLD_SERVERS
_ALL_ON = (True,) * OLD_SERVERS
_ALL_OFF = (False,) * OLD_SERVERS
_PILOT = (0, *(_FULL[1:]))


def plans() -> list[Plan]:
    """The project, step by step. Tests read this to recheck the ledger."""
    w = WORKLOADS_PER_OLD
    return [
        Plan(_FULL, _ALL_ON, 0, 0, "absent"),                  # legacy
        Plan(_FULL, _ALL_ON, 0, 0, "racked"),                  # rack
        Plan(_FULL, _ALL_ON, 0, 0, "standby"),                 # power
        Plan(_FULL, _ALL_ON, 0, 0, "online"),                  # post
        Plan(_FULL, _ALL_ON, 0, 0, "online"),                  # join
        Plan(_PILOT, _ALL_ON, 0, w, "online"),                 # pilot
        Plan(_EMPTY, _ALL_ON, 0, WORKLOADS_TOTAL, "online"),   # migrate
        Plan(_EMPTY, _ALL_ON, 0, WORKLOADS_TOTAL, "online"),   # soak
        Plan(_EMPTY, _ALL_OFF, 0, WORKLOADS_TOTAL, "online"),  # retire
        Plan(_EMPTY, _ALL_OFF, OLD_SERVERS, WORKLOADS_TOTAL, "online"),  # reclaim
        Plan(_EMPTY, _ALL_OFF, OLD_SERVERS, WORKLOADS_TOTAL, "online"),  # consolidated
    ]


def simulate() -> list[ConsolidateState]:
    """One server taking over a row's work, as pure data."""
    p = plans()
    return [
        _state(
            p[0],
            step=0,
            phase="legacy",
            label="Thirteen old servers carry everything",
            description=L(
                novice=(
                    "This is the starting point. On the left, thirteen "
                    "servers bought some years ago are all switched on. "
                    "Each one runs eight programs, which the trade calls "
                    "workloads, so there are 104 in all. Together the "
                    "thirteen fill 26 slots of a rack and draw about as "
                    "much power as three or four electric ovens left on, "
                    "5,200 watts in this example. Nothing is wrong with "
                    "them. They are simply old, and each year they cost "
                    "more to keep than the year before. The new server on "
                    "the right has not arrived yet."
                ),
                plain=(
                    "The old row is running: thirteen 2U two-socket "
                    "servers, 32 cores each, eight workloads each. That is "
                    "416 cores and 104 workloads in 26 rack units, drawing "
                    "about 5.2 kW (illustrative). The build is the twin's "
                    "example; Dell has not published the one behind its "
                    "13-to-1 figure. The R9825 is not in the rack yet, so "
                    "every counter on the new side reads zero."
                ),
                standard=(
                    "The row as it stands: thirteen two-socket 2U servers "
                    "of roughly Dell's 14th generation, each with two "
                    "16-core processors and eight four-core workloads, all "
                    "of them busy. That is 416 cores and 104 workloads in "
                    "26 rack units at about 5.2 kW (illustrative). "
                    "Thirteen is Dell's number, from its 13-to-1 claim for "
                    "the 18th generation; the build is the twin's, because "
                    "Dell's footnote is not published where the twin could "
                    "read it. The ledger starts here: 104 on the old row, "
                    "none on the new server, none stranded."
                ),
                technical=(
                    "Baseline: 13 x 2U 2S legacy hosts, 2 x 16 cores, "
                    "8 x 4-core workloads each, fully committed. 416 "
                    "cores, 104 workloads, 26U, ~5.2 kW (13 x 400 W, "
                    "illustrative). Ledger: onOld 104, onNew 0, stranded "
                    "0. New server absent."
                ),
                expert="13 x 2U, 416 cores, 104 workloads, 26U, ~5.2 kW. New side absent.",
            ),
            active_regions=[*OLD],
            elapsed_hours=0,
        ),
        _state(
            p[1],
            step=1,
            phase="rack",
            label="The R9825 is racked in three spare units",
            description=L(
                novice=(
                    "The new server arrives and is bolted into the rack. "
                    "It is 3 slots high. The small box at the bottom of "
                    "the map shows it at the same scale as the old stack, "
                    "and that is the honest picture: 3 slots beside 26. It "
                    "weighs about 43 kg, so two people lift it. Notice "
                    "that the rack is now fuller than before, 29 slots "
                    "instead of 26. Replacing something starts by adding "
                    "to it. The power cords are not in yet."
                ),
                plain=(
                    "The R9825 goes into three free rack units. Dell lists "
                    "it at 131.3 mm high, about 875 mm deep and 42.64 kg. "
                    "The footprint box on the map is drawn at the old "
                    "row's scale: 3U beside 26U. Occupied space goes up "
                    "first, from 26U to 29U, because the old row has to "
                    "stay until it is empty. No AC yet."
                ),
                standard=(
                    "The R9825 is racked: 3U, 131.3 mm high, about 875 mm "
                    "deep, 42.64 kg by Dell's figures. The footprint box "
                    "is drawn at the old row's scale, 3U against 26U. The "
                    "first effect of a consolidation is the opposite of "
                    "its purpose: rack space rises from 26U to 29U, and a "
                    "site with no three spare units, no spare power feed "
                    "and no spare switch ports cannot start. The server is "
                    "air-cooled, so it needs no coolant loop. No AC is "
                    "applied and the old row is untouched."
                ),
                technical=(
                    "R9825 racked, 3U (131.3 mm, ~875 mm deep, 42.64 kg, "
                    "Dell). rackUnitsOccupied 26 -> 29. Prerequisites: 3U "
                    "free, feed and port headroom. Air-cooled, no "
                    "facility change. No AC; ledger unchanged."
                ),
                expert="R9825 racked. 26U -> 29U. No AC. Ledger unchanged.",
            ),
            active_regions=[*OLD, "new-3u"],
            elapsed_hours=2,
        ),
        _state(
            p[2],
            step=2,
            phase="power",
            label="AC applied; the management controller wakes",
            description=L(
                novice=(
                    "The power cords go in. The server does not start. "
                    "Only its two power supplies and one small part wake "
                    "up: the management controller, called iDRAC. It is a "
                    "tiny separate computer inside the server with its "
                    "own network socket. Through it, someone in another "
                    "building can check the server's health and press its "
                    "power button. It uses very little power, about 15 "
                    "watts in this example. The old servers carry on "
                    "exactly as before."
                ),
                plain=(
                    "AC is applied. The supplies' standby output wakes "
                    "iDRAC, the management controller, at about 15 W "
                    "(illustrative), and nothing else. From here the "
                    "server is set up remotely: firmware checked, "
                    "settings applied, power button pressed over the "
                    "network. The old row still carries all 104 workloads."
                ),
                standard=(
                    "AC is applied and the supplies' standby output "
                    "brings up iDRAC, the always-on management "
                    "controller, at about 15 W (illustrative). The "
                    "processors, memory and fans are dark. The R770 twin "
                    "follows this part of a server's life step by step, "
                    "including the firmware check that happens before the "
                    "processors get power; here it is one step, because "
                    "this twin's subject is the row and not the box. The "
                    "old row is unchanged: 104 workloads, about 5.2 kW."
                ),
                technical=(
                    "AC on, standby rail only: iDRAC up at ~15 W "
                    "(illustrative), host dark. Remote configuration and "
                    "firmware baseline from here. See the R770 twin for "
                    "the standby-to-host sequence. Old row unchanged."
                ),
                expert="AC on. iDRAC on standby, ~15 W. Host dark. Old row unchanged.",
            ),
            active_regions=[*OLD, "new-3u", *PSUS, "idrac"],
            elapsed_hours=3,
        ),
        _state(
            p[3],
            step=3,
            phase="post",
            label="512 cores online",
            description=L(
                novice=(
                    "Now the server is switched on properly. Its two "
                    "processors wake, test their memory, and find the "
                    "drives and network cards. Each processor has 256 "
                    "cores, so the counter on the right jumps from 0 to "
                    "512 cores online. To put that in terms of the old "
                    "row: one of these two processors has as many cores "
                    "as eight of the old servers. The fans are turning "
                    "and the server draws about 600 watts doing nothing "
                    "yet. No programs have moved."
                ),
                plain=(
                    "The server is powered on. Both processors come up, "
                    "train their memory, find their devices and boot the "
                    "hypervisor from the boot mirror. Cores online goes "
                    "from 0 to 512: two processors of 256 cores each. "
                    "Idle draw is about 600 W (illustrative). No workload "
                    "has moved, so cores committed is still 0."
                ),
                standard=(
                    "The host powers on. Both EPYC processors come out of "
                    "reset, train the DDR5 fitted in 32 slots, enumerate "
                    "PCIe and boot the hypervisor from the BOSS mirror. "
                    "coresOnline goes from 0 to 512, 256 per socket, "
                    "which is Dell's listed maximum and the build this "
                    "twin assumes. One socket here holds as many cores as "
                    "eight of the old servers. The server idles at about "
                    "600 W (illustrative; Dell lists no processor power "
                    "ratings on its page). Nothing has moved: 0 of 512 "
                    "cores committed."
                ),
                technical=(
                    "Host power-on: DDR5 training across 32 slots, PCIe "
                    "enumeration, hypervisor boot from BOSS. coresOnline "
                    "0 -> 512 (2 x 256). Idle ~600 W (illustrative; TDP "
                    "not listed by Dell). coresCommitted 0."
                ),
                expert="POST, hypervisor up. 512 cores online, 0 committed. ~600 W idle.",
            ),
            active_regions=[*OLD, "new-3u", *NEW_SERVER],
            elapsed_hours=4,
            cycle_cost=2,
        ),
        _state(
            p[4],
            step=4,
            phase="join",
            label="Joined to the cluster; the sum is checked",
            description=L(
                novice=(
                    "The new server is connected to the same network as "
                    "the old ones and added to the group they belong to. "
                    "Before anything moves, somebody does the sum. The old "
                    "servers have 13 times 32 cores, which is 416. The "
                    "new server has 512. So everything fits with 96 cores "
                    "to spare, and that is without assuming a new core is "
                    "any faster than an old one, which it is. This is "
                    "also the moment when the most power is being used: "
                    "all thirteen old servers at full work plus the new "
                    "one idling, about 5,800 watts in this example."
                ),
                plain=(
                    "The R9825 joins the cluster and the network between "
                    "the two sides lights up. The capacity check: 13 x 32 "
                    "= 416 old cores against 512 new ones, leaving 96 "
                    "spare, with a new core counted as one old core. "
                    "Total power peaks here at about 5.8 kW "
                    "(illustrative): the whole old row loaded and the new "
                    "server idling. Nothing has moved yet."
                ),
                standard=(
                    "The R9825 joins the cluster and the capacity check "
                    "is done before anything moves. Counting a new core "
                    "as exactly one old core, the old row needs 416 "
                    "cores and the server has 512, so it fits with 96 to "
                    "spare. By the same count the server holds sixteen "
                    "servers of this build, but only nine of the densest "
                    "build of the old generation, two 28-core processors. "
                    "So 13 to 1 is true by core count for a mid-range old "
                    "row and needs each new core to do more work than an "
                    "old one for a dense old row. Dell has not published "
                    "which it "
                    "meant. Total draw peaks on this step at about 5.8 kW "
                    "(illustrative): a consolidation uses more power "
                    "before it uses less."
                ),
                technical=(
                    "Cluster join; migration network up. Capacity at 1:1 "
                    "core equivalence: 416 <= 512, headroom 96. "
                    "floor(512/32) = 16 hosts of this build; "
                    "floor(512/56) = 9 of a 2 x 28-core build, so 13:1 "
                    "against a dense row leans on per-core performance "
                    "(baseline unpublished). totalWatts peaks: ~5.2 kW + "
                    "~0.6 kW (illustrative)."
                ),
                expert="Joined. 416 <= 512, headroom 96. Fits 16 at 32c, 9 at 56c. Peak ~5.8 kW.",
            ),
            active_regions=[*OLD, "dc-network", "new-3u", *NEW_SERVER],
            elapsed_hours=24,
        ),
        _state(
            p[5],
            step=5,
            phase="pilot",
            label="Pilot: one old server's workloads move first",
            description=L(
                novice=(
                    "Nobody moves 104 programs at once. One old server "
                    "goes first, as a trial. Its eight programs are shut "
                    "down, one at a time, and started again on the new "
                    "server. Each is off for a few minutes, at a time "
                    "its owner agreed to. They have to be restarted "
                    "because the old servers use Intel processors and "
                    "the new one uses AMD, and a running program cannot "
                    "be slid from one kind to the other. Look at the "
                    "counters: 96 on the old row, 8 on the new server, "
                    "none lost. The emptied old server stays switched on."
                ),
                plain=(
                    "A pilot: the eight workloads on old server 1 move to "
                    "the R9825. Each is shut down, moved and started "
                    "again, one planned restart apiece, because the old "
                    "row is Intel and the new server is AMD and running "
                    "virtual machines do not move live between them. The "
                    "ledger reads 96 on the old row, 8 on the new server, "
                    "0 stranded, and 32 of 512 cores committed. Old "
                    "server 1 is empty but still powered, so it is not "
                    "counted as retired."
                ),
                standard=(
                    "The pilot moves old server 1's eight workloads. This "
                    "is where the brochure sum meets the hypervisor: the "
                    "old row is Intel and the R9825 is AMD, and "
                    "mainstream hypervisors do not live-migrate a running "
                    "virtual machine across processor vendors. Each "
                    "workload is shut down, re-registered on the new host "
                    "and started, so plannedRestarts rises with every "
                    "move and equals the number moved. The ledger: 96 on "
                    "the old row, 8 on the new server, 0 stranded; 32 of "
                    "512 cores committed. Old server 1 is drained but "
                    "left on, which costs about 250 W (illustrative) and "
                    "buys a way back. Drained is not retired."
                ),
                technical=(
                    "Pilot: 8 workloads from old-s01, cold migration "
                    "(cross-vendor, no live migration). plannedRestarts "
                    "8 = workloadsOnNew. Ledger 96 / 8 / 0. "
                    "coresCommitted 32 of 512. old-s01 drained, powered "
                    "(~250 W idle, illustrative), not retired."
                ),
                expert="Pilot: 8 moved cold. 96 / 8 / 0. 32 of 512 cores. s01 drained, still on.",
            ),
            active_regions=[*OLD, "dc-network", "new-3u", *NEW_SERVER],
            elapsed_hours=48,
            cycle_cost=2,
        ),
        _state(
            p[6],
            step=6,
            phase="migrate",
            label="The other twelve servers' workloads follow, one restart each",
            description=L(
                novice=(
                    "The trial worked, so the other twelve old servers "
                    "follow. This is the long part. Ninety-six programs "
                    "are moved in batches over about two weeks in this "
                    "example, each one shut down and restarted on the "
                    "new server at a time its owner has agreed to. "
                    "Nothing about the hardware makes this slow. People "
                    "and calendars do. At the end the counters read 0 on "
                    "the old row and 104 on the new server, with 104 "
                    "restarts, one each, and none lost. The new server "
                    "is using 416 of its 512 cores. All thirteen old "
                    "servers are still switched on, empty."
                ),
                plain=(
                    "The remaining 96 workloads move in waves over "
                    "maintenance windows, about two weeks in this "
                    "illustrative timeline. Each takes one planned "
                    "restart. At the end the ledger reads 0 on the old "
                    "row, 104 on the R9825, 0 stranded, 104 restarts. "
                    "The server has 416 of 512 cores committed and draws "
                    "about 1,850 W. The old row is empty but powered, "
                    "idling at about 3.25 kW, and none of it is retired "
                    "yet. Watts are illustrative."
                ),
                standard=(
                    "The other twelve servers are drained in waves, each "
                    "wave inside a maintenance window, about two weeks "
                    "end to end in this illustrative timeline. This is "
                    "the longest stage and the honest cost of the "
                    "project: the sum took a minute, and the move takes "
                    "104 planned restarts that somebody has to schedule "
                    "with 104 owners. When it ends the ledger reads 0 on "
                    "the old row, 104 on the new server and 0 stranded, "
                    "with plannedRestarts at 104. The R9825 has 416 of "
                    "512 cores committed and draws about 1,850 W "
                    "(illustrative), which has to fit inside one power "
                    "supply for the pair to be redundant. Every old "
                    "server is drained and every one is still on."
                ),
                technical=(
                    "Bulk cold migration in waves, ~2 weeks "
                    "(illustrative), max dwell. Ledger 0 / 104 / 0; "
                    "plannedRestarts 104. coresCommitted 416 of 512. "
                    "newWatts ~1,850 (600 + 3 W x 416, illustrative), "
                    "inside one 2,400 W or 3,200 W supply. Old row "
                    "drained, powered, ~3.25 kW idle; retired 0."
                ),
                expert="96 more moved cold. 0 / 104 / 0. 416 of 512 cores, ~1,850 W. Old row idle, on.",
            ),
            active_regions=[*OLD, "dc-network", "new-3u", *NEW_SERVER],
            elapsed_hours=384,
            cycle_cost=8,
        ),
        _state(
            p[7],
            step=7,
            phase="soak",
            label="Both sides powered: the old row is the way back",
            description=L(
                novice=(
                    "Everything now runs on the new server, and the old "
                    "servers are left switched on for a week with "
                    "nothing to do. That looks wasteful. It is a safety "
                    "net. If the new server showed a fault in its first "
                    "week under real work, the programs could be put "
                    "back where they came from. Nothing changes on the "
                    "counters during this step, and that is what "
                    "everyone is hoping for. The old row is using about "
                    "3,250 watts to do no work, which is the price of "
                    "the safety net."
                ),
                plain=(
                    "A week's soak (illustrative). The R9825 carries all "
                    "104 workloads under real load while the empty old "
                    "row stays powered as a fallback. The ledger does "
                    "not move. The idle row costs about 3.25 kW for the "
                    "week, so total draw is still about 5.1 kW, close to "
                    "where it started. No server is retired, because "
                    "none is off."
                ),
                standard=(
                    "The soak. For a week in this illustrative timeline "
                    "the R9825 runs everything under production load and "
                    "the drained old row stays powered. Nothing on the "
                    "ledger moves, and the step exists to show that "
                    "nothing should. The cost is plain on the power "
                    "counters: about 3.25 kW of idle servers beside "
                    "about 1.85 kW of working one, 5.1 kW in all, barely "
                    "below the 5.2 kW the project started at. A "
                    "consolidation has saved nothing until the old "
                    "machines are off, and oldServersRetired still reads "
                    "zero for exactly that reason."
                ),
                technical=(
                    "Soak, ~1 week (illustrative). Ledger static at 0 / "
                    "104 / 0. oldWatts ~3.25 kW (13 x 250 W idle), "
                    "newWatts ~1.85 kW, total ~5.1 kW versus 5.2 kW "
                    "baseline. oldServersPowered 13, retired 0."
                ),
                expert="Soak. Ledger static. ~5.1 kW total. 13 powered, 0 retired.",
            ),
            active_regions=[*OLD, "dc-network", "new-3u", *NEW_SERVER],
            elapsed_hours=552,
            cycle_cost=3,
        ),
        _state(
            p[8],
            step=8,
            phase="retire",
            label="Thirteen old servers powered off, none holding a workload",
            description=L(
                novice=(
                    "The week passed without trouble, so the old servers "
                    "are switched off. This is the step the whole "
                    "project was for. Look at the left of the map: all "
                    "thirteen have gone dark. Now look at the counters. "
                    "Old servers retired has gone from 0 to 13. Programs "
                    "stranded still reads 0, because every server was "
                    "empty before it was switched off; the twin checks "
                    "that server by server. Power has dropped from about "
                    "5,100 watts to about 1,850. The old servers are "
                    "still bolted in the rack, so the space has not come "
                    "back yet."
                ),
                plain=(
                    "The old row is powered off. Each of the thirteen "
                    "held zero workloads when its power went, so "
                    "stranded stays 0 and oldServersRetired goes from 0 "
                    "to 13 in one step. Total draw falls from about 5.1 "
                    "kW to about 1.85 kW (illustrative), roughly a third "
                    "of the 5.2 kW the row drew at the start. The "
                    "chassis are still in the rack, so 29U is still "
                    "occupied."
                ),
                standard=(
                    "The old row is powered off, and this is where the "
                    "claim is settled. oldServersRetired counts servers "
                    "that are both drained and off; it goes from 0 to "
                    "13 here and not a step earlier. workloadsStranded "
                    "counts workloads on a powered-off server and is "
                    "computed from the same per-server plan, so it would "
                    "have caught a server switched off with something "
                    "still on it. It reads 0. Draw falls to the R9825's "
                    "alone, about 1.85 kW against the 5.2 kW the row "
                    "started at (illustrative): the first step on which "
                    "the project uses less power than doing nothing. "
                    "The dead chassis still occupy 26U."
                ),
                technical=(
                    "Old row powered off. retired = drained and off: 0 "
                    "-> 13. stranded (workloads on unpowered hosts plus "
                    "unaccounted) = 0, computed per host. totalWatts "
                    "~5.1 kW -> ~1.85 kW (baseline 5.2 kW, "
                    "illustrative). rackUnitsOccupied still 29."
                ),
                expert="13 off, all drained. retired 13, stranded 0. ~1.85 kW. Still 29U.",
            ),
            active_regions=["new-3u", *NEW_SERVER],
            elapsed_hours=554,
        ),
        _state(
            p[9],
            step=9,
            phase="reclaim",
            label="The old row is pulled: 23 rack units come back",
            description=L(
                novice=(
                    "The thirteen dead servers are unbolted and taken "
                    "out. Their drives are wiped or destroyed first, "
                    "because they held real data. The rack goes from 29 "
                    "slots in use to 3. That is 23 slots more than were "
                    "free when the project started, enough for most of "
                    "another rack's worth of equipment, with the power "
                    "and network sockets that go with it. The map still "
                    "shows the old servers as outlines so you can "
                    "compare the sizes."
                ),
                plain=(
                    "The old chassis come out of the rack after their "
                    "drives are sanitized. Occupied space falls from 29U "
                    "to 3U, a net 23U freed against the 26U the project "
                    "started with. Twenty-six power cords and the old "
                    "row's switch ports come back as well. The map keeps "
                    "the old servers drawn, unlit, for comparison."
                ),
                standard=(
                    "The old chassis are pulled, their drives sanitized "
                    "and the hardware sent for reuse or recycling. "
                    "rackUnitsOccupied falls from 29 to 3: against the "
                    "26U the project began with, 23U are free. So are "
                    "twenty-six supply cords and thirteen servers' worth "
                    "of switch ports. Space was the last counter to "
                    "improve and the first to get worse, which is the "
                    "shape every counter in this trace has."
                ),
                technical=(
                    "Decommission: sanitize, de-rack. rackUnitsOccupied "
                    "29 -> 3; net 23U freed versus the 26U baseline, "
                    "plus 26 feeds and the row's switch ports. Ledger "
                    "unchanged."
                ),
                expert="Old row de-racked. 29U -> 3U, 23U freed. Ledger unchanged.",
            ),
            active_regions=["new-3u", *NEW_SERVER],
            elapsed_hours=560,
        ),
        _state(
            p[10],
            step=10,
            phase="consolidated",
            label="One server, 104 workloads, three rack units",
            description=L(
                novice=(
                    "This is the end state. One server in 3 slots runs "
                    "the 104 programs that thirteen servers in 26 slots "
                    "ran before, on about a third of the power in this "
                    "example, with 96 cores to spare. Every program was "
                    "restarted once and none was lost. One thing has got "
                    "worse and it matters. Before, a broken server "
                    "stopped 8 programs. Now a broken server stops all "
                    "104. So nobody sensible buys just one. A second "
                    "identical server stands by, which makes the real "
                    "swap thirteen for two. That is still a large "
                    "saving, and it is the honest number."
                ),
                plain=(
                    "Final state: 104 workloads on one R9825, 416 of 512 "
                    "cores committed, 3U, about 1.85 kW against 5.2 kW "
                    "(illustrative). Thirteen servers retired, 104 "
                    "planned restarts, nothing stranded. The cost is "
                    "concentration: one server failing used to stop 8 "
                    "workloads and now stops 104. In practice that means "
                    "a second server for failover, so the ratio people "
                    "actually buy is 13 to 2."
                ),
                standard=(
                    "The end state: one R9825 in 3U carries the 104 "
                    "workloads that thirteen servers carried in 26U, "
                    "with 416 of 512 cores committed and about 1.85 kW "
                    "where the row drew about 5.2 kW (illustrative). "
                    "The counters hold the argument: 13 retired, 23U "
                    "freed, 104 planned restarts, zero stranded on "
                    "every step. Two things the sum leaves out. First, "
                    "the failure domain: one host down used to stop 8 "
                    "workloads and now stops 104, so a real design "
                    "pairs the server with a second for failover, and "
                    "the ratio that survives contact with an "
                    "availability requirement is 13 to 2. Second, "
                    "software licensed per core does not shrink with the "
                    "rack: 416 committed cores are 416 committed cores. "
                    "The one-socket R9815 is the same idea at half the "
                    "size, and the M9825 twin is the same processor "
                    "generation at rack scale, in liquid."
                ),
                technical=(
                    "Final: 104 workloads, coresCommitted 416 of 512, "
                    "3U, ~1.85 kW versus ~5.2 kW (illustrative). retired "
                    "13, 23U freed, plannedRestarts 104, stranded 0 "
                    "throughout. Caveats: failure domain 8 -> 104 "
                    "workloads per host, so N+1 makes it 13:2; per-core "
                    "licences track committed cores, not rack units. "
                    "Siblings: R9815 (1S 2U), M9825 (rack-scale, DLC)."
                ),
                expert="104 on one host, 416 of 512 cores, 3U, ~1.85 kW. 13 retired, 0 stranded. HA makes it 13:2.",
            ),
            active_regions=["new-3u", *NEW_SERVER],
            elapsed_hours=561,
        ),
    ]
