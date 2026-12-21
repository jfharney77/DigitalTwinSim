"""Pure feed engine for the PowerEdge R860.

``simulate()`` returns the deterministic trace of one four-socket 2U server
on two power supplies: a light build that either supply can carry, a full
build that either 2,400 W supply can carry on a 200 to 240 V feed, and the
same build on a 100 to 120 V feed, where each supply gives 1,400 W and
neither can. Same purity rule as every other twin in this repo: no FastAPI,
no IO, no timers, no randomness. The frontend owns the playback clock; each
``FeedState`` is plain data. The trace carries no clock field: nothing here
has a published duration.

Every counter in a state is computed from a small per-step plan: which build
is installed, which supplies, at which voltage, how many supplies are
present and whether the build is running. Nothing is typed in twice.

What is sourced and what is not (README.md has the full split).

Read on 2026-12-19: four sockets, up to 60 cores each, 64 DDR5 slots, 16 TB,
five supplies with their class and input range, up to six fans, eight PCIe
slots (Dell's product page); two supplies with 1+1 redundancy, what each
gives at 100 to 120 V (1,050 W for the 1,100 W and 1,400 W supplies, 1,400 W
for the 2,400 W supply), the cords, the efficiency targets, the ten supported
processors and the thermal tables (Dell's R860 Technical Guide, Rev. A05);
the two processors' TDP, eight memory channels, 4800 MT/s with one DIMM per
channel and 4400 MT/s with two (Intel, and the same guide).

Estimates: every part's watts except the processors', the wall watts and
amps, and the builds themselves.

The rule
--------

A supply's rating is its DC output, so the verdict compares DC with DC:

    redundant  <=>  build watts <= one supply's output at this voltage

With ``present`` supplies fitted, ``offered = present x output``,
``carried = min(demand, offered)``, ``spare = offered - carried`` and
``shortfall = demand - carried``. The twin does not model what the server does
about a shortfall. Dell's guide says only "If there is a PSU failure, system
performance may be reduced". It also lists a peak output for each supply
(2,380 W for the 2,400 W unit at low line) with no duration, so the verdict
uses the continuous rating.
"""

from __future__ import annotations

from typing import NamedTuple

from . import build as builds
from . import restrictions, supplies
from .leveling import L
from .models import Arithmetic, BuildRow, FeedState, PartRow, ProcessorRow, SupplyRow, VerdictRow

# --- Sourced (Dell's product page, read 2026-12-19) --------------------------

SOCKETS = 4                  # up to four processors
CORES_PER_SOCKET = 60        # up to 60 cores per processor
DIMM_SLOTS = 64              # 64 DDR5 DIMM slots
MEMORY_TOTAL_GB = 16 * 1024  # maximum RAM 16 TB
FAN_COUNT = 6                # up to six fans
PCIE_SLOTS = 8               # eight PCIe slots

# --- Sourced (Intel, both processors, read 2026-12-19) ------------------------

CHANNELS_PER_SOCKET = builds.CHANNELS_PER_SOCKET
SPEED_1DPC_MTS = 4800
SPEED_2DPC_MTS = 4400

#: The four-socket sibling this twin is compared with (DellPowerEdgeR960).
SIBLING_SUPPLY_BAYS = 4

# --- Map regions -----------------------------------------------------------

FANS = [f"fan-{i}" for i in range(1, FAN_COUNT + 1)]
CPUS = [f"cpu-{i}" for i in range(1, SOCKETS + 1)]
PSUS = [f"psu-{i}" for i in range(1, supplies.SUPPLY_BAYS + 1)]
FEEDS = [f"feed-{i}" for i in range(1, supplies.SUPPLY_BAYS + 1)]
PCIE = [f"pcie-{i}" for i in range(1, PCIE_SLOTS + 1)]
BANKS = [f"dimm-{s}{b}" for s in range(1, SOCKETS + 1) for b in "ab"]
PERIPHERALS = ["drive-bay", "boss", *PCIE, "ocp"]
#: The supply and feed that are taken out on the pull steps.
PULLED = 2


def memory_speed_mts(dimms_per_channel: int) -> int:
    return SPEED_2DPC_MTS if dimms_per_channel >= 2 else SPEED_1DPC_MTS


# --- Tables served beside the trace ----------------------------------------


def supply_rows() -> list[SupplyRow]:
    rows = []
    for s in supplies.SUPPLIES.values():
        rows.append(SupplyRow(
            id=s.id, label=s.label, grade=s.grade, rated_watts=s.rated_w,
            voltage_range=s.voltage_range, voltage_source=supplies.PRODUCT_PAGE,
            high_line_watts=s.rated_w, high_line_source=supplies.RATINGS,
            low_line_watts=s.low_line_w, low_line_source=supplies.RATINGS,
            peak_high_watts=s.peak_high_w, peak_low_watts=s.peak_low_w,
            cord=s.cord, cord_source=supplies.CORDS,
        ))
    return rows


def build_rows() -> list[BuildRow]:
    rows = []
    for b in builds.BUILDS.values():
        per_channel = builds.dimms_per_channel(b)
        rows.append(BuildRow(
            id=b.id, label=b.label, summary=b.summary, supply_id=b.supply_id,
            parts=[PartRow(id=p.id, label=p.label, qty=p.qty, watts_each=p.watts_each,
                           watts=p.watts, tag=p.tag, source=p.source) for p in b.parts],
            watts=builds.dc_watts(b),
            sourced_watts=builds.sourced_watts(b),
            estimated_watts=builds.estimated_watts(b),
            processors=b.part("cpu").qty,
            cores=b.part("cpu").qty * b.cores_per_processor,
            dimms=builds.dimms(b),
            dimms_per_channel=per_channel,
            memory_gb=builds.memory_gb(b),
            memory_speed_mts=memory_speed_mts(per_channel),
        ))
    return rows


def matrix() -> list[VerdictRow]:
    """Every build on every supply at both voltages."""
    rows = []
    for b in builds.BUILDS.values():
        watts = builds.dc_watts(b)
        for s in supplies.SUPPLIES.values():
            for line in supplies.LINES:
                one = supplies.single_supply_watts(s.id, line)
                verdict = supplies.redundant(watts, s.id, line)
                rows.append(VerdictRow(
                    build=b.id, supply_id=s.id, line=line, rated=one is not None,
                    single_supply_watts=one, redundant=verdict.redundant,
                    headroom_watts=verdict.headroom_w,
                    estimate_scale_at_flip=(
                        None if one is None
                        else round(builds.estimate_scale_at_flip(b, one), 2)),
                    reason=verdict.reason,
                ))
    return rows


def processor_rows() -> list[ProcessorRow]:
    """Every processor Dell supports, against the largest low-line output."""
    one = supplies.largest_low_line().low_line_w
    others = builds.estimated_watts(builds.BUILDS["light"])
    rows = []
    for p in restrictions.PROCESSORS:
        four = SOCKETS * p.tdp_w
        rows.append(ProcessorRow(
            id=p.id, cores=p.cores, tdp_watts=p.tdp_w, four_watts=four,
            left_at_low_line_watts=one - four,
            light_parts_redundant_low=four + others <= one,
            inlet_limit_c=restrictions.inlet(p.id, builds.LAYOUT).limit_c,
            inlet_note=restrictions.inlet_note(p.id, builds.LAYOUT),
        ))
    return rows


def arithmetic() -> Arithmetic:
    biggest = supplies.largest_low_line()
    return Arithmetic(
        sockets=SOCKETS,
        cores_per_socket=CORES_PER_SOCKET,
        dimm_slots=DIMM_SLOTS,
        dimms_per_socket=DIMM_SLOTS // SOCKETS,
        channels_per_socket=CHANNELS_PER_SOCKET,
        memory_total_gb=MEMORY_TOTAL_GB,
        speed_one_per_channel_mts=SPEED_1DPC_MTS,
        speed_two_per_channel_mts=SPEED_2DPC_MTS,
        supply_bays=supplies.SUPPLY_BAYS,
        supply_bays_source=supplies.SUPPLY_BAYS_SOURCE,
        fans=FAN_COUNT,
        pcie_slots=PCIE_SLOTS,
        high_line_volts=supplies.LINE_VOLTS["high"],
        low_line_volts=supplies.LINE_VOLTS["low"],
        largest_low_line_watts=biggest.low_line_w,
        largest_low_line_supply=biggest.label,
        full_processor_watts=builds.sourced_watts(builds.BUILDS["full"]),
        sibling_supply_bays=SIBLING_SUPPLY_BAYS,
    )


NOTES = [
    "A supply's rating is its DC output, so the verdict compares the build's DC watts "
    "with one supply's output. Wall watts and amps are a separate estimate.",
    "Only the processors' watts are sourced (their TDP, from Intel and from Dell's guide). Every other part's watts are "
    "the twin's estimates; the table shows how far they could move before each verdict flips.",
    "Memory is the largest estimate: 8 W a DIMM. Dell prints 7.7 W and 12 W for 64 GB "
    "modules in another server's manual (R760xs). At 12 W the full build is 2,544 W and only "
    "the 2,800 W supply carries it alone; the light build is 1,354 W and still holds on 1,400 W.",
    "The ratings at each voltage, the two bays and the cords are from Dell's R860 Technical "
    "Guide, Rev. A05. The same table lists a higher peak output for each supply (2,380 W for "
    "the 2,400 W unit at 100 to 120 V) and does not say how long it lasts, so no verdict uses it.",
    "The twin does not model what the server does when one supply cannot carry the build. "
    "Dell's guide says only that system performance may be reduced after a supply failure.",
    "Wall watts are an estimate. At 200 to 240 V they use the efficiency targets in Dell's "
    "guide, which names no voltage for them; at 100 to 120 V the 80 PLUS minimum for a "
    "non-redundant 115 V supply of the same class stands in.",
    "Dell's tables disagree on the inlet limit for processors of 330 W or more: 35 °C in one "
    "table and 30 °C in another for the same chassis. The twin shows the lower.",
]


# --- The per-step plan and the counters computed from it -------------------


class Plan(NamedTuple):
    """What is fitted and how it is fed at one step. Everything else is derived."""

    phase: str
    build: str
    supply: str
    line: str
    present: int = 2
    running: bool = True
    booted: bool = True


def lit(plan: Plan) -> list[str]:
    """The regions that are powered at a step."""
    live_psus = PSUS[:plan.present]
    live_feeds = FEEDS[:plan.present]
    if not plan.booted:
        return [*live_feeds, *live_psus, "idrac"]
    build = builds.BUILDS[plan.build]
    banks = BANKS if builds.dimms(build) == DIMM_SLOTS else [b for b in BANKS if b.endswith("a")]
    return [*live_feeds, *live_psus, "idrac", *FANS, *CPUS, *banks, *PERIPHERALS]


def _state(step: int, plan: Plan, label: str, description: str, cycle_cost: int = 1) -> FeedState:
    build = builds.BUILDS[plan.build]
    supply = supplies.SUPPLIES[plan.supply]
    watts = builds.dc_watts(build)
    one = supplies.single_supply_watts(plan.supply, plan.line)
    if one is None:
        raise ValueError(f"the {supply.label} supply is not rated at {plan.line} line")
    demand = watts if plan.running else 0
    offered = plan.present * one
    carried = min(demand, offered)
    eff, wall_w, amps = builds.wall(carried, plan.supply, plan.line, plan.present)
    per_channel = builds.dimms_per_channel(build)
    return FeedState(
        step=step, phase=plan.phase, label=label, description=description,
        active_regions=lit(plan),
        build=plan.build, supply_id=supply.id, supply_label=supply.label,
        line=plan.line, feed_volts=supplies.LINE_VOLTS[plan.line],
        supplies_present=plan.present,
        processors_online=build.part("cpu").qty if plan.booted else 0,
        dimms_installed=builds.dimms(build),
        memory_gb=builds.memory_gb(build),
        memory_speed_mts=memory_speed_mts(per_channel),
        build_watts=watts,
        sourced_watts=builds.sourced_watts(build),
        estimated_watts=builds.estimated_watts(build),
        demand_watts=demand,
        single_supply_watts=one,
        offered_watts=offered,
        carried_watts=carried,
        spare_watts=offered - carried,
        shortfall_watts=demand - carried,
        per_supply_watts=round(carried / plan.present) if plan.present else 0,
        redundant_at_this_voltage=watts <= one,
        headroom_watts=one - watts,
        survivor_load_percent=round(100 * watts / one, 1),
        efficiency_percent=round(100 * eff, 1),
        wall_watts=wall_w,
        wall_amps_per_feed=round(amps, 1),
        cycle_cost=cycle_cost,
    )


def plans() -> list[Plan]:
    return [
        Plan("standby", "light", "1400", "high", running=False, booted=False),
        Plan("post", "light", "1400", "high", running=False),
        Plan("light-build", "light", "1400", "high"),
        Plan("light-pull", "light", "1400", "high", present=1),
        Plan("full-build", "full", "2400", "high"),
        Plan("full-pull-high", "full", "2400", "high", present=1),
        Plan("low-line", "full", "2400", "low"),
        Plan("full-pull-low", "full", "2400", "low", present=1),
        Plan("restored", "full", "2400", "high"),
    ]


def simulate() -> list[FeedState]:
    """The deterministic trace. Labels and prose are below; every number in
    them is asserted against the state by ``tests/test_engine.py``."""
    return [_state(i, plan, *_PROSE[plan.phase]) for i, plan in enumerate(plans())]


# --- Labels and prose, by phase ----------------------------------------------
# (label, description, cycle_cost). Kept apart from the arithmetic so that a
# reader of the model does not have to read the copy.

_PROSE: dict[str, tuple] = {}
_PROSE["standby"] = ("AC applied; two supplies, two feeds", L(
    novice=(
        "The server is plugged in but not started. It has two power "
        "supplies at the back, each on its own cable from the wall. A power "
        "supply turns mains electricity into the low voltages the parts use. "
        "Two are fitted so that one can fail, or its cable can be pulled, "
        "and the server keeps running on the other. That only works if one "
        "supply by itself is big enough for everything inside. Right now "
        "only a small management computer is awake."
    ),
    plain=(
        "Power is connected and the server is off. Two power supplies are "
        "fitted, each on its own feed. Having two is for redundancy: if one "
        "fails, the other must run the whole server alone. Only the "
        "management controller is awake."
    ),
    standard=(
        "AC is applied on a 200 to 240 V feed and only iDRAC is awake. The "
        "chassis takes two supplies, here two 1,400 W Platinum units, where "
        "the four-socket 4U sibling takes four. With two, redundancy is 1+1: "
        "either supply alone has to carry the whole build. Dell's technical "
        "guide says the same: two supplies with 1+1 redundancy."
    ),
    technical=(
        "Standby on 200 to 240 V: two 1,400 W Platinum supplies, two feeds, "
        "iDRAC up. Two bays (Technical Guide) against the R960's four, "
        "so the only redundant arrangement is 1+1."
    ),
    expert="Standby, 200-240 V, 2 x 1,400 W Platinum. Two bays: redundancy is 1+1.",
))

_PROSE["post"] = ("Four processors out of reset", L(
    novice=(
        "The server starts. All four processors wake up and count the "
        "memory: 32 modules in this build, eight for each processor. Dell "
        "says the server can take four processors with up to 60 cores each "
        "and 64 memory modules. This first build is a modest one, with "
        "24-core processors and half the memory slots filled."
    ),
    plain=(
        "Power on. Four processors come up and find 32 memory modules, "
        "eight each. This is the light build: 24-core processors and half "
        "of the 64 memory slots in use."
    ),
    standard=(
        "Four sockets come out of reset in the light build: four 24-core "
        "Xeon Gold 6418H processors and 32 DIMMs, one per channel, so memory "
        "runs at 4800 MT/s. The 6418H is one of the ten processors Dell's "
        "guide lists for this server, which takes up to four of up to 60 "
        "cores each and has 64 DDR5 slots. Two processors sit on the "
        "system board and two on a second board above it."
    ),
    technical=(
        "POST, light build: 4 x Xeon Gold 6418H (24 cores, S4S), 32 RDIMMs "
        "at 1DPC, 4800 MT/s. One of ten SKUs in Dell's Table 3; two sockets "
        "on the system board, two on the PEM board."
    ),
    expert="POST: 4 x 6418H, 32 RDIMMs, 1DPC, 4800 MT/s.",
))

_PROSE["light-build"] = ("Light build: either 1,400 W supply can carry it", L(
    novice=(
        "The light build is running. Adding up its parts, it needs 1,226 "
        "watts. Only the processors' share of that, 740 watts, comes from "
        "Intel; the other 486 watts are this twin's estimates for memory, "
        "drives, cards, fans and the board. Each supply can give 1,400 "
        "watts. The two share the work, 613 watts each. And because 1,226 "
        "is less than 1,400, one supply could do it all by itself with 174 "
        "watts to spare. So this build is safe against losing a supply."
    ),
    plain=(
        "The light build needs 1,226 W: 740 W of processors (Intel's "
        "figure) and 486 W of estimated parts. Each supply gives 1,400 W, "
        "and the two share the load at 613 W each. One supply alone would "
        "have 174 W spare, so the build is redundant."
    ),
    standard=(
        "The light build's planning figure is 1,226 W DC: 740 W is four "
        "185 W processor TDPs (Intel) and 486 W is estimates for 32 DIMMs, "
        "four NVMe drives, two cards, six fans and the board. Two 1,400 W "
        "supplies share it at 613 W each. One supply's 1,400 W covers 1,226 "
        "W with 174 W spare, so 1+1 holds at 200 to 240 V. The estimated "
        "parts could be 1.36 times larger before it stopped holding."
    ),
    technical=(
        "Light build 1,226 W DC (740 W TDP sourced, 486 W estimated) on 2 x "
        "1,400 W at high line: 613 W each, survivor load 87.6%, headroom "
        "174 W. Verdict holds until the estimates scale by 1.36."
    ),
    expert="Light: 1,226 W on 2 x 1,400 W, 200-240 V. 1+1 holds, 174 W headroom, flip at 1.36x estimates.",
))

_PROSE["light-pull"] = ("One supply pulled: the other carries the light build", L(
    novice=(
        "One supply is pulled out, as if it had failed. The other now "
        "carries all 1,226 watts by itself. It can give 1,400, so it has "
        "174 to spare, and the server keeps running. This is what two "
        "supplies are for."
    ),
    plain=(
        "Supply 2 is removed. Supply 1 carries the whole 1,226 W, 88% of "
        "its 1,400 W, with 174 W spare. Nothing stops."
    ),
    standard=(
        "Supply 2 is pulled on the 200 to 240 V feed. Supply 1 carries all "
        "1,226 W, 87.6% of its 1,400 W, with 174 W spare and no shortfall. "
        "The draw on the remaining feed is about 6.7 A at 200 V, worked from "
        "the efficiency targets in Dell's guide (estimate)."
    ),
    technical=(
        "PSU 2 out at high line: PSU 1 at 1,226 of 1,400 W (87.6%), spare "
        "174 W, shortfall 0. About 1,331 W and 6.7 A at the wall "
        "(estimate, Dell's Platinum targets)."
    ),
    expert="PSU 2 pulled, 200-240 V: survivor 1,226/1,400 W, spare 174 W.",
))

_PROSE["full-build"] = ("Full build: needs the 2,400 W supplies", L(
    novice=(
        "Now the server is built out: four 60-core processors and all 64 "
        "memory slots filled. The processors alone are 1,400 watts by "
        "Intel's figure, and the twin estimates 888 watts for everything "
        "else, 2,288 in all. A 1,400 watt supply could never carry that by "
        "itself, so this build has two 2,400 watt supplies instead. One of "
        "those can carry 2,288 with 112 to spare. So on this kind of mains, "
        "200 to 240 volts, the build is still safe against losing a supply."
    ),
    plain=(
        "The full build has four 60-core processors and 64 memory modules. "
        "It needs 2,288 W: 1,400 W of processors (Intel) and 888 W of "
        "estimated parts. It is fitted with two 2,400 W supplies. One "
        "alone would have 112 W spare, so the build is redundant on a 200 "
        "to 240 V feed."
    ),
    standard=(
        "The full build: four 350 W Xeon Platinum 8490H processors (Intel's "
        "TDP, 1,400 W) and 888 W of estimates for 64 DIMMs, eight NVMe "
        "drives, four cards, six fans and the board, 2,288 W DC. With two "
        "DIMMs on every channel memory runs at 4400 MT/s. Of Dell's five "
        "supplies only the 2,400 W and 2,800 W can carry 2,288 W alone, so "
        "the build has two 2,400 W Platinum units: 1,144 W each, 112 W of "
        "headroom on one, and 1+1 holds at 200 to 240 V. "
        "The margin is thin: estimates 13% too low would use it up."
    ),
    technical=(
        "Full build 2,288 W DC (1,400 W TDP sourced, 888 W estimated), "
        "2DPC at 4400 MT/s, on 2 x 2,400 W Platinum at high line: 1,144 W "
        "each, survivor load 95.3%, headroom 112 W. The 1,800 W supply "
        "falls 488 W short. Holds until the estimates scale by 1.13."
    ),
    expert="Full: 2,288 W on 2 x 2,400 W, 200-240 V. 1+1 holds, 112 W headroom, flip at 1.13x estimates.",
))

_PROSE["full-pull-high"] = ("One supply pulled at 200 to 240 V: the other carries the full build", L(
    novice=(
        "One supply is pulled again, with the big build running. The other "
        "takes all 2,288 watts. It is rated for 2,400, so it is working at "
        "95 percent of what it can give, with 112 watts left. The server "
        "keeps running."
    ),
    plain=(
        "Supply 2 is removed. Supply 1 carries 2,288 W, 95% of its 2,400 "
        "W, with 112 W spare. The server stays up."
    ),
    standard=(
        "Supply 2 is pulled at 200 to 240 V. Supply 1 carries 2,288 W, "
        "95.3% of its 2,400 W, with 112 W spare and no shortfall. The "
        "remaining feed draws about 12.5 A at 200 V (estimate)."
    ),
    technical=(
        "PSU 2 out at high line: PSU 1 at 2,288 of 2,400 W (95.3%), spare "
        "112 W, shortfall 0. About 2,494 W and 12.5 A at the wall "
        "(estimate)."
    ),
    expert="PSU 2 pulled, 200-240 V: survivor 2,288/2,400 W, spare 112 W.",
))

_PROSE["low-line"] = ("The same build on a 100 to 120 V feed: redundancy is lost", L(
    novice=(
        "The same server, with the same two supplies, is now plugged into "
        "ordinary 120 volt mains. Nothing inside has changed. But a 2,400 "
        "watt supply does not give 2,400 watts on low voltage. On Dell's "
        "figures it gives 1,400. Both supplies are working, so together "
        "they offer 2,800 watts and the server runs normally at 1,144 "
        "each. The catch is hidden: if one supply were lost, the other "
        "could give 1,400 watts to a server that needs 2,288. The server is "
        "running, but it is no longer protected. And the four processors "
        "alone account for 1,400 watts, so no choice of memory or drives "
        "would fix it."
    ),
    plain=(
        "The feed is now 100 to 120 V. Each 2,400 W supply gives only "
        "1,400 W at that voltage. Together they still offer 2,800 W, so "
        "the 2,288 W build runs. But one supply alone is 888 W short, so "
        "the build is no longer redundant. The processors alone take all "
        "1,400 W."
    ),
    standard=(
        "The build moves to a 100 to 120 V feed. A 2,400 W supply gives "
        "1,400 W there (Dell's technical guide, Table 32), so the pair "
        "offers 2,800 W and carries 2,288 W at 1,144 W each: the server "
        "runs and nothing looks wrong. But one supply's 1,400 W is 888 W "
        "less than the build, so 1+1 is gone. 1,400 W is also the largest "
        "figure any supply on Dell's list gives at this voltage, and the "
        "1,800 W and 2,800 W units are listed for 200 to 240 V only. Four "
        "350 W processors are 1,400 W by themselves, so no estimate "
        "rescues the verdict."
    ),
    technical=(
        "Low line: 2,400 W derates to 1,400 W (Technical Guide, Table 32). "
        "Offered 2 x 1,400 = 2,800 W, carried 2,288 W, 1,144 W each. "
        "Survivor would need 163.4% of its output: headroom -888 W, 1+1 "
        "lost. 1,400 W is the largest low-line output on the list; 1,800 "
        "and 2,800 W are 200 to 240 V only. Sourced TDP alone is 1,400 W: "
        "flip scale 0."
    ),
    expert="100-120 V: 2,400 W gives 1,400 W. 2,288 W runs on two, not on one (-888 W). No supply on the list restores 1+1.",
))

_PROSE["full-pull-low"] = ("One supply pulled at 100 to 120 V: the other cannot carry it", L(
    novice=(
        "Now one supply is pulled on the 120 volt mains. The one that is "
        "left can give 1,400 watts. The server needs 2,288. That leaves "
        "888 watts that nothing is supplying. Dell's guide says only that "
        "the server's performance may be reduced when a supply fails. It "
        "does not say by how much, or what happens with a gap this large, "
        "so this twin only shows the gap."
    ),
    plain=(
        "Supply 2 is removed on the 100 to 120 V feed. Supply 1 offers "
        "1,400 W and the build needs 2,288 W, a 888 W shortfall. Dell's "
        "guide says performance may be reduced after a supply failure and "
        "gives no figure, so the twin stops at the gap."
    ),
    standard=(
        "Supply 2 is pulled at 100 to 120 V. Supply 1 offers 1,400 W "
        "against a 2,288 W build: 1,400 W carried, nothing spare, a "
        "shortfall of 888 W. At full output it would draw about 13.1 A at "
        "120 V (estimate). Dell's guide says that after a supply failure "
        "system performance may be reduced, and gives no amount. It also "
        "lists a 2,380 W peak for this supply at low line, above the "
        "build, with no duration, so the twin does not count on it."
    ),
    technical=(
        "PSU 2 out at low line: offered 1,400 W, demand 2,288 W, carried "
        "1,400 W, shortfall 888 W. About 1,573 W and 13.1 A at the wall "
        "at full output (estimate). Dell: performance \"may be reduced\" on "
        "PSU failure. Low-line peak is 2,380 W, duration not given; not "
        "used. Response not modelled."
    ),
    expert="PSU 2 pulled, 100-120 V: 1,400 W offered, 2,288 W asked, 888 W short. Response not modelled.",
))

_PROSE["restored"] = ("Back on 200 to 240 V with both supplies: redundant again", L(
    novice=(
        "The server goes back on 200 to 240 volt mains with both supplies "
        "in. Each supply gives its full 2,400 watts again, and one alone "
        "can carry the 2,288 watt build. The protection is back. Nothing "
        "in the server changed during any of this. Only the wall did."
    ),
    plain=(
        "Both supplies are fitted and the feed is 200 to 240 V again. One "
        "supply gives 2,400 W, enough for the 2,288 W build with 112 W "
        "spare. The build is redundant again, and the only thing that "
        "changed was the feed."
    ),
    standard=(
        "Both supplies are back on a 200 to 240 V feed: 2,400 W each, "
        "1,144 W carried by each, 112 W of headroom on one, 1+1 holds. "
        "The server's parts never changed across these steps. The feed's "
        "voltage alone took the redundancy away and gave it back."
    ),
    technical=(
        "High line, 2 x 2,400 W: 1,144 W each, headroom 112 W, 1+1 "
        "restored. Same build throughout; only the feed voltage moved."
    ),
    expert="200-240 V, both supplies: 1+1 restored at 112 W headroom. Only the feed changed.",
))
