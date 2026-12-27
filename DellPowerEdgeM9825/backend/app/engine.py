"""Pure rack bring-up engine for the PowerEdge M9825.

``simulate()`` returns the deterministic trace of an IR7000 rack of CPU-only,
liquid-cooled sleds from dry and dark to steady full load. Same purity rule
as every other twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock, and each ``PowerOnState``
is plain data the renderer consumes. ``cycle_cost`` marks the long stage
(firmware and DDR5 memory training on every node) so the UI dwells on it.

The one idea is density without GPUs: the number that matters is cores per
rack, and a core is online only if the rack can pay for it twice. So the
engine keeps two budgets and one ledger.

* The watt budget: ``usable_shelf_watts`` is what the energized power
  shelves deliver with one held in reserve; the load never exceeds it.
* The coolant budget: ``coolant_capacity_watts`` is the processor heat the
  flow can carry inside the allowed temperature rise.
* ``cores_supported`` is the least of what the slots, the watts and the
  coolant can carry, and ``cores_online`` never exceeds it.
* The heat ledger: each component's heat is routed by where it sits. The
  processors sit on a cold-plate branch, so their heat goes to liquid;
  memory, I/O and standby electronics sit in the air lane, so theirs goes
  to the rear door. ``liquid_watts + air_watts == it_watts`` exactly.

The node count (72 two-socket nodes per rack) is the published geometry of
the M9825's predecessor, the M7725, carried over; Dell has not published the
M9825's. Wattages, flows and timings are illustrative; favor a correct
mental model over measured numbers (project scope guardrail).
"""

from __future__ import annotations

from twinkit import fluids

from .anatomy import (
    CORES_PER_NODE,
    ENCLOSURES,
    NODES_PER_RACK,
    SLEDS,
    SOCKETS_PER_NODE,
    enclosure_regions,
)
from .leveling import L
from .models import PowerOnState

# The IR7000's power shelf: six 5,500 W supplies (Dell, M7725 spec sheet).
SHELF_WATTS = 33_000
#: This twin's rack: five shelves fitted, one held in reserve (N+1).
SHELVES_INSTALLED = 5
SHELVES_RESERVE = 1

#: The coolant is of the PG25 class. Its properties are read from the shared
#: table: Dow's typical properties for DOWFROST at 30 % propylene glycol by
#: volume (``twinkit.fluids.DOWFROST_30V``), the nearest table to PG25 that
#: was opened. Neither Dell nor the table says what PG25 itself measures.
COOLANT_FLUID = fluids.DOWFROST_30V
#: Temperature the properties are read at. Illustrative: a mid-loop coolant
#: temperature, and a printed row of the table (so nothing is interpolated).
COOLANT_DESIGN_TEMP_C = 40.0
COOLANT_CP_J_PER_KG_K = fluids.cp(COOLANT_FLUID, COOLANT_DESIGN_TEMP_C) * 1000.0
COOLANT_DENSITY_KG_PER_L = fluids.rho(COOLANT_FLUID, COOLANT_DESIGN_TEMP_C) / 1000.0
PRIMING_FLOW_LPM = 40
DESIGN_FLOW_LPM = 120
#: The largest supply-to-return rise the loop is run at (illustrative).
MAX_COOLANT_RISE_C = 12.0

#: Component kinds whose heat goes into a cold-plate branch. Everything else
#: a node dissipates stays in air and is carried to the rear door.
ON_COLD_PLATE = frozenset({"cpu"})

# Illustrative per-node budgets (watts, one two-socket sled). The top 6th
# Gen EPYC model is reported at a 600 W default rating; 550 W per processor
# is used here as a full-load figure, so 1,100 W for the pair.
_STANDBY_W = 30                                   # iDRAC and standby rails
_RELEASED = {"cpu": 160, "memory": 60, "io": 30}  # power applied, in reset
_POST = {"cpu": 400, "memory": 170, "io": 40}     # firmware, memory training
_BOOTED = {"cpu": 420, "memory": 170, "io": 60}   # operating system idle
_LINKED = {"cpu": 420, "memory": 170, "io": 90}   # network links up
_FULL = {"cpu": 1100, "memory": 260, "io": 110}   # every core busy

#: What one node costs at full load, and how much of that is processor heat.
NODE_FULL_WATTS = _STANDBY_W + sum(_FULL.values())    # 1,500
NODE_FULL_CPU_WATTS = _FULL["cpu"]                    # 1,100

#: The plant that runs before anything is powered, and never stops.
PLANT = ["cdu", "facility-water", "supply-manifold", "return-manifold"]


def _ids(prefix: str, sleds: list[str] | None = None) -> list[str]:
    """Region ids with a given prefix on every drawn enclosure (lockstep by
    construction), optionally limited to some sleds."""
    out = []
    for e in ENCLOSURES:
        for rid in enclosure_regions(e):
            if not rid.startswith(prefix):
                continue
            if sleds is not None and rid.split("-")[1] not in sleds:
                continue
            out.append(rid)
    return out


BRANCHES = _ids("branch-")


def _sled_regions(sleds: list[str]) -> list[str]:
    return _ids("cpu", sleds) + _ids("mem-", sleds) + _ids("io-", sleds)


def usable_shelf_watts(shelves_on: int) -> int:
    """Watts the energized shelves deliver with the reserve shelf held back."""
    return max(shelves_on - SHELVES_RESERVE, 0) * SHELF_WATTS


def coolant_capacity_watts(flow_lpm: int) -> int:
    """Processor heat the flow can carry inside the allowed rise:
    Q = m_dot * cp * dT_max."""
    m_dot = flow_lpm / 60.0 * COOLANT_DENSITY_KG_PER_L
    return int(m_dot * COOLANT_CP_J_PER_KG_K * MAX_COOLANT_RISE_C)


def cores_supported(slot_nodes: int, usable_watts: int, flow_lpm: int) -> int:
    """Cores the rack can pay for: the least of three limits, in whole nodes.

    Slots are how many nodes physically fit. Watts are how many nodes the
    usable shelf capacity can run at full load. Coolant is how many nodes'
    processor heat the flow can carry inside the allowed rise. A core that
    any one of the three cannot cover is not supported."""
    by_watts = usable_watts // NODE_FULL_WATTS
    by_coolant = coolant_capacity_watts(flow_lpm) // NODE_FULL_CPU_WATTS
    return min(slot_nodes, by_watts, by_coolant) * CORES_PER_NODE


def heat_ledger(per_node: dict[str, int], nodes: int, standby_nodes: int) -> tuple[int, int, int]:
    """(it_watts, liquid_watts, air_watts) for the rack.

    ``per_node`` is one node's electrical budget by component and ``nodes``
    how many nodes are running it; ``standby_nodes`` draw the standby load.
    Heat is routed by where each component sits: a component on a cold-plate
    branch (the processors) heats the liquid, and anything else, standby
    electronics included, heats the air. Nothing is created or lost, so the
    two exits sum to the electrical load exactly."""
    liquid = sum(w for k, w in per_node.items() if k in ON_COLD_PLATE) * nodes
    air = (
        sum(w for k, w in per_node.items() if k not in ON_COLD_PLATE) * nodes
        + _STANDBY_W * standby_nodes
    )
    return liquid + air, liquid, air


def coolant_rise_c(liquid_watts: int, flow_lpm: int) -> float:
    """Return-minus-supply temperature: Q = m_dot * cp * dT, solved for dT.
    Only the cold plates' heat is in this loop."""
    if flow_lpm == 0:
        return 0.0
    m_dot = flow_lpm / 60.0 * COOLANT_DENSITY_KG_PER_L
    return round(liquid_watts / (m_dot * COOLANT_CP_J_PER_KG_K), 1)


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    per_node: dict[str, int],
    nodes: int = 0,
    shelves_on: int = 0,
    flow_lpm: int,
    elapsed: int,
    cost: int = 1,
    booted: bool = False,
    fabric: bool = False,
) -> PowerOnState:
    standby_nodes = NODES_PER_RACK if shelves_on else 0
    it, liquid, air = heat_ledger(per_node, nodes, standby_nodes)
    capacity = usable_shelf_watts(shelves_on)
    return PowerOnState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        it_watts=it,
        liquid_watts=liquid,
        air_watts=air,
        shelf_capacity_watts=capacity,
        shelf_headroom_watts=capacity - it,
        flow_lpm=flow_lpm,
        coolant_rise_c=coolant_rise_c(liquid, flow_lpm),
        sockets_powered=nodes * SOCKETS_PER_NODE,
        cores_online=nodes * CORES_PER_NODE if booted else 0,
        cores_supported=cores_supported(NODES_PER_RACK, capacity, flow_lpm),
        fabric_up=fabric,
        elapsed_seconds=elapsed,
        cycle_cost=cost,
    )


_LOOP = PLANT + BRANCHES
_POWERED = _LOOP + ["power-shelves", "rack-mgmt", "rear-door"]
_ALL_SLEDS = _sled_regions(SLEDS)
_HALF = NODES_PER_RACK // 2


def simulate() -> list[PowerOnState]:
    """The rack's journey from dry and dark to steady full load, as pure data."""
    return [
        _state(
            step=0,
            phase="off",
            label="Racked and plumbed, dry and dark",
            description=L(
                novice=(
                    "The rack stands in the data hall, switched off, with its "
                    "cooling pipes still empty. It has been connected to "
                    "electricity and to the building's water. Inside are 72 "
                    "computers in this model, each a flat tray called a sled, "
                    "and each sled carries two large processors. There are no "
                    "graphics chips anywhere. Look at the counters on the "
                    "right: cores online is zero, and so is the number of "
                    "cores the rack can pay for, because right now it has "
                    "neither power nor cooling to spend. Dell announced this "
                    "machine in May 2026 and has not published how many sleds "
                    "fit in a rack, so the 72 is borrowed from the previous "
                    "model, and every wattage you will see is a reasonable "
                    "guess, not a measurement."
                ),
                plain=(
                    "The rack is installed, wired to power and plumbed to the "
                    "building's water, but dry and dark. In this model it "
                    "holds 72 two-socket sleds and no GPUs. Cores online is "
                    "zero and cores supported is zero: the rack has no watts "
                    "and no coolant to pay for a core yet. Dell announced the "
                    "M9825 in May 2026 without publishing its nodes per rack; "
                    "72 is the previous model's figure, and the wattages are "
                    "illustrative."
                ),
                standard=(
                    "An IR7000 rack of M9825 sleds stands installed, cabled "
                    "to power and plumbed to facility water, dry and dark. "
                    "This twin's rack holds 72 two-socket sleds, the "
                    "published maximum of the M7725 it succeeds, because "
                    "Dell has not published the M9825's own nodes per rack. "
                    "There is no GPU in it. Two counters start at zero and "
                    "carry the whole trace: cores online, and cores "
                    "supported, the number of cores the rack's slots, usable "
                    "shelf watts and coolant flow can carry. With no shelf "
                    "energized and no flow, nothing is supported, whatever "
                    "the slot count says. Dell announced the M9825 on May "
                    "19, 2026 with availability in the second half of 2026; "
                    "wattages and timings here are illustrative."
                ),
                technical=(
                    "Installed, power and facility water connected, loop "
                    "dry, shelves off. 72 two-socket nodes (M7725 geometry; "
                    "M9825 nodes per rack unpublished). coresOnline = "
                    "coresSupported = 0: no watts, no flow. Announced "
                    "2026-05-19, 2H 2026 (Dell); values illustrative."
                ),
                expert=(
                    "Dry, dark, shelves off. 72 nodes assumed. Supported = 0: "
                    "no watts, no flow. Illustrative values."
                ),
            ),
            active=[],
            per_node={},
            flow_lpm=0,
            elapsed=0,
        ),
        _state(
            step=1,
            phase="fill",
            label="The loop fills and the pumps start",
            description=L(
                novice=(
                    "The first thing to arrive is liquid, not electricity. "
                    "Coolant, a mix of water and antifreeze, flows in from "
                    "the coolant plant at the bottom of the rack. It rises up "
                    "the pipe on the left, runs along the channel under each "
                    "row of processors, and comes back down the pipe on the "
                    "right. Air bubbles are bled out, because a bubble "
                    "trapped in a cooling plate leaves a hot spot. Then the "
                    "pumps start turning slowly. One of the two things the "
                    "rack needs is beginning to exist, but cores supported "
                    "still reads zero: liquid alone pays for nothing, because "
                    "there is no electricity yet."
                ),
                plain=(
                    "The coolant distribution unit (CDU) at the bottom of the "
                    "rack fills the loop: up the supply manifold on the left, "
                    "through the cold-plate branch under each enclosure's "
                    "processors, back down the return manifold on the right. "
                    "Air is bled out and the pumps start at a low rate. The "
                    "coolant budget has begun, but cores supported is still "
                    "zero, because the watt budget does not exist yet."
                ),
                standard=(
                    "The coolant distribution unit (CDU: pumps plus a "
                    "liquid-to-liquid heat exchanger that hands heat to "
                    "facility water) fills the rack's loop. Coolant rises "
                    "the supply manifold on the left, runs through the "
                    "cold-plate branch under every enclosure's processors in "
                    "parallel, and returns down the right-hand manifold. The "
                    "loop is degassed, since trapped air in a cold plate "
                    "insulates exactly where heat must cross, and the pumps "
                    "start at a priming rate. One of the rack's two budgets "
                    "now has a first entry. Cores supported stays at zero "
                    "all the same: it is the least of three limits, and the "
                    "watt limit is still zero."
                ),
                technical=(
                    "CDU fills the secondary loop: supply manifold, parallel "
                    "cold-plate branches, return manifold; degas; pumps at "
                    "priming flow (40 L/min, illustrative). Coolant budget "
                    "nonzero, watt budget zero, so coresSupported = 0."
                ),
                expert=(
                    "Fill, degas, prime at 40 L/min. Shelves off: "
                    "supported = min(...) = 0."
                ),
            ),
            active=_LOOP,
            per_node={},
            flow_lpm=PRIMING_FLOW_LPM,
            elapsed=600,
            cost=2,
        ),
        _state(
            step=2,
            phase="verify",
            label="Every branch checked for leaks and flow",
            description=L(
                novice=(
                    "The pumps come up to full speed, and each row's cooling "
                    "channel is checked on its own. Is any liquid escaping, "
                    "especially at the couplings where a sled plugs into the "
                    "pipes? Is enough liquid flowing under every processor? A "
                    "processor in this rack can turn more than 500 watts into "
                    "heat in a space smaller than a playing card, and air "
                    "cannot carry that away fast enough, so a processor "
                    "without liquid under it must not be allowed to work. "
                    "When the check passes, the cooling half of the bill is "
                    "ready. The rack still cannot run a single core, because "
                    "the other half, electricity, has not been switched on."
                ),
                plain=(
                    "The pumps ramp to design flow and each cold-plate branch "
                    "is verified on its own: pressure holds (no leaks, above "
                    "all at the quick disconnects where sleds couple to the "
                    "manifolds), and flow reaches what its four cold plates "
                    "need. These processors are too dense to cool with air, "
                    "so a branch without flow means four processors that "
                    "must stay off. The coolant budget is now in place. "
                    "Cores supported is still zero until the shelves are on."
                ),
                standard=(
                    "The pumps ramp to design flow and every cold-plate "
                    "branch is verified on its own: a pressure hold proves "
                    "there are no leaks, especially at the quick disconnects "
                    "where each sled couples to the manifolds, and the "
                    "branch's flow must reach the rate its four cold plates "
                    "need. This is the stage the IR7000 twin dwells on. A "
                    "256-core processor at full load is beyond what air can "
                    "cool in a sled this dense, so a branch without flow is "
                    "four processors that may not run. At 120 L/min "
                    "(illustrative) the loop could carry the processor heat "
                    "of 86 nodes inside its allowed 12 °C rise, more than "
                    "the 72 the rack holds. The coolant budget is ready; the "
                    "watt budget is still zero, so cores supported is too. "
                    "Dell has not published a commissioning sequence for the "
                    "M9825; this is the twin's model of it."
                ),
                technical=(
                    "Pumps to design flow (120 L/min, illustrative); "
                    "per-branch pressure-decay leak test and flow check. "
                    "Coolant capacity at 12 °C max rise: ~95.5 kW, 86 nodes "
                    "of CPU heat vs 72 slots. Shelves off: coresSupported "
                    "= 0. Commissioning sequence modeled, not published."
                ),
                expert=(
                    "Per-branch leak + flow verify at 120 L/min. Coolant "
                    "covers 86 nodes; watts cover 0. Modeled sequence."
                ),
            ),
            active=_LOOP,
            per_node={},
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=1500,
            cost=4,
        ),
        _state(
            step=3,
            phase="power",
            label="Shelves energize — both budgets now exist",
            description=L(
                novice=(
                    "Now the electricity. The power shelves at the top of the "
                    "rack switch on. This model has five of them, and each "
                    "can supply 33 kilowatts, about what 25 homes use. One "
                    "shelf is kept as a spare in case another fails, so the "
                    "rack plans to live on four: 132 kilowatts. A small "
                    "always-on computer in every sled, called the iDRAC, "
                    "wakes up on a trickle of standby power. And look at the "
                    "cores supported counter: it has jumped from zero to "
                    "36,864. For the first time the rack has both the "
                    "electricity and the cooling to pay for every core it "
                    "has room for. None of them is running yet. That counter "
                    "is a promise, not a result."
                ),
                plain=(
                    "The five power shelves energize the busbar. Each shelf "
                    "is 33 kW; one is held in reserve, so 132 kW is usable. "
                    "Every sled's iDRAC (the always-on management "
                    "controller) wakes on standby power, about 2 kW across "
                    "the rack, all of it left in air. With watts and coolant "
                    "both available, cores supported jumps from zero to "
                    "36,864: the rack can now pay for every core it has "
                    "slots for. Cores online is still zero."
                ),
                standard=(
                    "The power shelves energize the busbar. This twin's rack "
                    "has five IR7000 shelves of 33 kW each (six 5,500 W "
                    "supplies per shelf, per Dell's M7725 specification) and "
                    "holds one in reserve, so 132 kW is usable. Standby "
                    "power reaches the sleds and every iDRAC (integrated "
                    "Dell Remote Access Controller, the small always-on "
                    "computer that supervises a server) wakes and "
                    "inventories its hardware: about 2 kW across the rack, "
                    "none of it under a cold plate, so the ledger books all "
                    "of it to air and the rear door. This is the step where "
                    "cores supported leaves zero. Slots allow 72 nodes, the "
                    "usable watts allow 88 at 1,500 W each, the coolant "
                    "allows 84, and the least of the three is the slots: "
                    "36,864 cores. The rack as built is sized so that "
                    "neither budget is the one that says no."
                ),
                technical=(
                    "5 × 33 kW shelves up, N+1: 132 kW usable. Standby "
                    "~2.2 kW (72 × 30 W, illustrative), all to air. "
                    "coresSupported = min(72 slots, 88 by watts, 84 by "
                    "coolant) × 512 = 36,864. coresOnline = 0."
                ),
                expert=(
                    "Shelves up, 132 kW usable (N+1). Supported = "
                    "min(72, 88, 84) × 512 = 36,864. Online 0."
                ),
            ),
            active=_POWERED,
            per_node={},
            shelves_on=SHELVES_INSTALLED,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=1560,
        ),
        _state(
            step=4,
            phase="wave",
            label="First wave — one sled in every enclosure",
            description=L(
                novice=(
                    "The sleds are not all switched on at once. If 72 "
                    "computers drew their first gulp of electricity in the "
                    "same instant, the power shelves would see a sudden "
                    "spike. So the rack's manager lets them go in two "
                    "groups. Each slot in the rack holds two sleds side by "
                    "side, and the first group is the left-hand sled in "
                    "every slot: 36 sleds, 72 processors. They have power "
                    "but are not doing anything useful yet. Notice that the "
                    "liquid-heat counter has left zero for the first time. "
                    "That is processor heat, and it goes into the channel "
                    "under the processors. Everything else still warms the "
                    "air."
                ),
                plain=(
                    "Rack management releases the sleds in two waves so the "
                    "shelves never see all 72 nodes switch on together. The "
                    "first wave is sled A of every enclosure: 36 nodes, 72 "
                    "sockets. The processors come out of reset drawing "
                    "little, and the heat ledger now has two entries: "
                    "processor heat into the cold-plate branch, everything "
                    "else into air. Cores online is still zero; a powered "
                    "socket is not a usable core."
                ),
                standard=(
                    "Rack management releases the sleds for power in two "
                    "waves, so the shelves never see the inrush of all 72 "
                    "nodes at once. The first wave is sled A of every "
                    "enclosure: 36 nodes, 72 sockets. Their processors come "
                    "out of reset at a small fraction of full power, and the "
                    "heat ledger gets its second column. Heat is booked by "
                    "where a part sits: the processors sit on a cold-plate "
                    "branch, so their watts go to liquid; memory, I/O and "
                    "standby electronics sit in the air lane, so theirs go "
                    "to the rear door. The two columns sum to the load "
                    "exactly, on this step and every other. Sockets powered "
                    "reads 72 and cores online still reads zero: a core "
                    "counts only when an operating system can schedule work "
                    "on it. The two-wave release is this twin's model; Dell "
                    "has not published the M9825's power sequencing."
                ),
                technical=(
                    "Wave 1: sled A of each enclosure, 36 nodes, "
                    "socketsPowered 72, ~11 kW (illustrative). Ledger "
                    "routed by placement: CPU to liquid, memory/I/O/standby "
                    "to air; liquidWatts + airWatts == itWatts. "
                    "coresOnline 0. Sequencing modeled, not published."
                ),
                expert=(
                    "Wave 1: 36 nodes, 72 sockets, ~11 kW. CPU heat to "
                    "plates, rest to air. Online 0."
                ),
            ),
            active=_POWERED + _sled_regions(["a"]),
            per_node=_RELEASED,
            nodes=_HALF,
            shelves_on=SHELVES_INSTALLED,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=1590,
        ),
        _state(
            step=5,
            phase="wave",
            label="Second wave — all 144 sockets powered",
            description=L(
                novice=(
                    "The second group follows: the right-hand sled in every "
                    "slot. Now all 72 sleds have power, which means all 144 "
                    "processors. Between them they hold 36,864 cores, but "
                    "the cores online counter still says zero, and that is "
                    "honest. A processor with power is like a car with the "
                    "ignition on and nobody in the driver's seat. Nothing "
                    "can use these cores until each computer has checked "
                    "itself, tuned its memory and started its operating "
                    "system. Those steps come next."
                ),
                plain=(
                    "The second wave powers sled B of every enclosure. All "
                    "72 nodes and all 144 sockets now have power, drawing "
                    "about 20 kW in reset. Cores online is still zero: no "
                    "node has run its firmware or booted an operating "
                    "system. The shelves have 112 kW of headroom, which the "
                    "next steps will spend."
                ),
                standard=(
                    "The second wave releases sled B of every enclosure. "
                    "All 72 nodes are powered: 144 sockets, 36,864 cores of "
                    "silicon, about 20 kW in reset (illustrative). Cores "
                    "online remains zero, and the gap between the two "
                    "numbers is deliberate. Sockets powered measures what "
                    "the shelves are feeding; cores online measures what a "
                    "scheduler can use. Shelf headroom reads about 112 kW of "
                    "the 132 kW usable, and it is that headroom, not the "
                    "slot count, that the remaining steps draw down."
                ),
                technical=(
                    "Wave 2: sled B, all 72 nodes, socketsPowered 144, "
                    "~20 kW (illustrative), headroom ~112 kW of 132 kW. "
                    "coresOnline 0 until OS boot."
                ),
                expert=(
                    "Wave 2: 144 sockets, ~20 kW, headroom ~112 kW. "
                    "Online 0."
                ),
            ),
            active=_POWERED + _ALL_SLEDS,
            per_node=_RELEASED,
            nodes=NODES_PER_RACK,
            shelves_on=SHELVES_INSTALLED,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=1620,
        ),
        _state(
            step=6,
            phase="post",
            label="Firmware and memory training on 72 nodes",
            description=L(
                novice=(
                    "This is the slowest step of the whole start-up. Every "
                    "one of the 72 computers runs its built-in start-up "
                    "program, and the longest part of that is tuning the "
                    "memory. Memory chips and processors talk over "
                    "hundreds of very fast wires, and each wire has to be "
                    "timed individually, a little like tuning every string "
                    "of a piano before a concert. A machine with this many "
                    "cores carries a great deal of memory, so there is a "
                    "great deal to tune. All 72 do it at the same time, "
                    "which is why the rack's power more than doubles here. "
                    "You may know this step from an ordinary server: it is "
                    "the long pause before anything appears on screen. "
                    "Here it happens 72 times at once."
                ),
                plain=(
                    "The longest stage. Every node runs its firmware (POST, "
                    "the power-on self-test) and trains its DDR5 memory: the "
                    "processor tunes the timing of every memory signal "
                    "before it will trust it. More cores need more memory, "
                    "so there is a lot to train. All 72 nodes train in "
                    "parallel and the load rises to about 46 kW. It is the "
                    "same wait the R760 twin dwells on, in every sled at "
                    "once. Cores online is still zero."
                ),
                standard=(
                    "The longest stage in the trace. Every node runs POST "
                    "(the power-on self-test) and trains its DDR5 memory: "
                    "for each memory channel the processor sweeps signal "
                    "timings and voltages until every bit reads back "
                    "reliably, then stores the result. Memory scales with "
                    "cores, and a 512-core node needs a great deal of it, "
                    "so this is where a CPU-dense machine spends its "
                    "bring-up time, the same stage the R760 twin dwells on. "
                    "It is a cost paid per node, not per rack: all 72 nodes "
                    "train in parallel, so the wait is one node's wait, and "
                    "the load is 72 nodes' load, about 46 kW (illustrative). "
                    "Dell has not published the M9825's memory slot count "
                    "or capacity; third-party coverage reports up to 8 TB "
                    "per socket."
                ),
                technical=(
                    "Max-dwell stage. POST plus DDR5 training (per-channel "
                    "timing and voltage sweeps) on 72 nodes in parallel; "
                    "~46 kW (illustrative), CPU share to plates. DIMM count "
                    "and capacity unpublished (8 TB/socket per third-party "
                    "coverage). coresOnline 0."
                ),
                expert=(
                    "Max dwell: POST + DDR5 training, 72 nodes parallel, "
                    "~46 kW. Online 0."
                ),
            ),
            active=_POWERED + _ALL_SLEDS,
            per_node=_POST,
            nodes=NODES_PER_RACK,
            shelves_on=SHELVES_INSTALLED,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=2220,
            cost=6,
        ),
        _state(
            step=7,
            phase="boot",
            label="Operating systems boot — 36,864 cores online",
            description=L(
                novice=(
                    "Each computer now starts its operating system, the "
                    "software that hands out work to the cores. The moment "
                    "it is running, that computer's 512 cores can be given "
                    "jobs, and the cores online counter jumps from zero to "
                    "36,864. That is the number this rack exists for. For "
                    "comparison, Dell says the previous model reached about "
                    "27,000 cores in the same kind of rack. Compare the two "
                    "counters: cores online equals cores supported. Every "
                    "core that is switched on is one the rack has the power "
                    "and the cooling to run flat out. Right now they are "
                    "idling, so the rack is using less than half of what "
                    "its shelves can supply."
                ),
                plain=(
                    "The operating systems boot and the cores become "
                    "schedulable: cores online goes from zero to 36,864 "
                    "(72 nodes × 2 sockets × 256 cores). That equals cores "
                    "supported, so every online core is covered by both "
                    "budgets. The same rack of the previous model, the "
                    "M7725, reached about 27,000 cores by Dell's figure. "
                    "At idle the rack draws about 49 kW of its 132 kW."
                ),
                standard=(
                    "The operating systems boot, and the hero counter "
                    "moves: cores online goes from zero to 36,864, which is "
                    "72 nodes × 2 sockets × 256 cores. It now equals cores "
                    "supported. That equality is the design: the rack was "
                    "given enough shelves and enough flow that every core "
                    "it has slots for can be run at full load, so nothing "
                    "is stranded. For scale, Dell quotes 27,000 cores per "
                    "rack for the M7725 with 72 nodes of 192-core "
                    "processors; the same node count with 256-core "
                    "processors is a third more. The 36,864 is this twin's "
                    "arithmetic on the M7725's geometry, not a figure Dell "
                    "has published for the M9825. The cores are idle, and "
                    "the rack draws about 49 kW (illustrative)."
                ),
                technical=(
                    "OS boot: coresOnline 0 to 36,864 = 72 × 2 × 256 = "
                    "coresSupported. M7725 reference: 72 × 2 × 192 = "
                    "27,648 (Dell: 27K). 36,864 is twin arithmetic, not a "
                    "Dell M9825 figure. Idle ~49 kW (illustrative)."
                ),
                expert=(
                    "Boot: 36,864 cores online = supported. M7725: 27K. "
                    "Twin arithmetic. Idle ~49 kW."
                ),
            ),
            active=_POWERED + _ALL_SLEDS,
            per_node=_BOOTED,
            nodes=NODES_PER_RACK,
            shelves_on=SHELVES_INSTALLED,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=2400,
            cost=2,
            booted=True,
        ),
        _state(
            step=8,
            phase="fabric",
            label="Network cards join the cluster fabric",
            description=L(
                novice=(
                    "Each sled's network card connects to the data hall's "
                    "network. This matters more here than in most machines. "
                    "A rack with graphics chips often has special private "
                    "wiring that joins those chips together. This rack has "
                    "nothing like that. Its 72 computers are separate "
                    "machines, and the only way they can work on one big "
                    "problem together is by passing messages over the "
                    "network. Once the links are up, a job can be spread "
                    "across all 36,864 cores. The network cards sit in the "
                    "stream of air, not under a cooling plate, so their "
                    "heat joins the air column of the ledger."
                ),
                plain=(
                    "The network cards link up. With no GPUs there is no "
                    "NVLink or similar scale-up wiring in this rack: the 72 "
                    "nodes are separate servers, and the network is what "
                    "makes them a cluster. Jobs spread across nodes by "
                    "passing messages, usually with MPI (the Message "
                    "Passing Interface). The cards sit in the air lane, so "
                    "their extra watts go to the rear door."
                ),
                standard=(
                    "Every sled's network card trains its link onto the "
                    "cluster fabric. The GPU racks in this repo have a "
                    "scale-up fabric inside the rack (NVLink on the XE9712 "
                    "and XE8812). This rack has none, and does not need "
                    "one: its 72 nodes are ordinary two-socket servers, and "
                    "the work they are bought for, such as simulation, "
                    "electronic design and large batch computing, is "
                    "divided across nodes and joined by the network, "
                    "typically with MPI (the Message Passing Interface). "
                    "Dell has not published the M9825's network options; "
                    "its predecessor offered an OCP network card and two "
                    "PCIe slots per node. The cards sit in the air lane, so "
                    "their watts are booked to air."
                ),
                technical=(
                    "NICs link-train to the cluster fabric; no in-rack "
                    "scale-up fabric exists. 72 independent 2S nodes, "
                    "MPI-style scale-out. M9825 I/O options unpublished "
                    "(M7725: OCP 3.0 + 2 × PCIe Gen5 x16). NIC heat to air."
                ),
                expert=(
                    "NICs up. No scale-up fabric; 72 nodes join over the "
                    "network. NIC heat to air."
                ),
            ),
            active=_POWERED + _ids("io-"),
            per_node=_LINKED,
            nodes=NODES_PER_RACK,
            shelves_on=SHELVES_INSTALLED,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=2460,
            booted=True,
            fabric=True,
        ),
        _state(
            step=9,
            phase="load",
            label="Full load — every core paid for in watts and coolant",
            description=L(
                novice=(
                    "A big job starts and every core goes to work. The "
                    "rack's power climbs to about 108 kilowatts in this "
                    "model, roughly what 80 homes use. This is the moment "
                    "the two bills come due, and both are covered. The "
                    "power shelves can supply 132 kilowatts with one shelf "
                    "spare, so 24 kilowatts are left over. The liquid is "
                    "carrying away about 79 kilowatts of processor heat and "
                    "comes out about 10 degrees warmer than it went in, "
                    "inside its limit of 12. The remaining 29 kilowatts, "
                    "from memory and the other parts, warm the air and are "
                    "removed at the back door of the rack. Add the liquid "
                    "heat and the air heat and you get the power going in, "
                    "to the watt. If the rack had one power shelf fewer, or "
                    "a quarter less flow, it could not run all of these "
                    "cores at once."
                ),
                plain=(
                    "A job loads every core and the rack reaches about "
                    "108 kW (illustrative). Both budgets cover it. Watts: "
                    "132 kW usable, so 24 kW of headroom with a shelf in "
                    "reserve. Coolant: about 79 kW of processor heat at "
                    "120 L/min is a 10 °C rise, inside the 12 °C limit. "
                    "The other 29 kW stays in air and goes to the rear "
                    "door. Liquid plus air equals the load exactly. With "
                    "four shelves, or with flow cut by a quarter, cores "
                    "supported would fall below 36,864."
                ),
                standard=(
                    "A job loads every core, and the rack reaches about "
                    "108 kW in this illustrative trace: 1,500 W per node, "
                    "of which 1,100 W is the two processors. This is the "
                    "step the twin exists for, because both bills arrive "
                    "at once and both are covered. The watt budget: 132 kW "
                    "usable with one shelf in reserve, so 24 kW of "
                    "headroom. The coolant budget: about 79 kW of "
                    "processor heat at 120 L/min is a rise of about 10 °C "
                    "(Q = ṁ·cp·ΔT, illustrative PG25-class coolant), "
                    "inside the 12 °C the loop is run at. The ledger "
                    "closes with no tolerance: 79 kW into the cold plates "
                    "plus 29 kW left in air equals the load. About 73% of "
                    "this rack's heat is CPU heat, where in a GPU rack the "
                    "processors are a footnote. The bound is real: with "
                    "four shelves instead of five, the watts cover 66 "
                    "nodes, and with flow cut to 90 L/min the coolant "
                    "covers 65, so in either case some of these 36,864 "
                    "cores could not be run. The engine's tests check both."
                ),
                technical=(
                    "Load to ~108 kW (72 × 1,500 W, illustrative). "
                    "Headroom 24 kW of 132 kW (N+1). liquidWatts 79.2 kW "
                    "(CPU only, 73%), airWatts 28.8 kW, sum == itWatts "
                    "exactly. ΔT ≈ 10.0 °C at 120 L/min vs 12 °C limit. "
                    "Counterfactuals: 4 shelves cover 66 nodes; 90 L/min "
                    "covers 65."
                ),
                expert=(
                    "~108 kW; headroom 24 kW (N+1). 79.2 kW to plates, "
                    "28.8 kW to air, exact. ΔT ≈ 10 °C of 12. "
                    "One shelf or 25% flow less: cores stranded."
                ),
            ),
            active=_POWERED + _ALL_SLEDS,
            per_node=_FULL,
            nodes=NODES_PER_RACK,
            shelves_on=SHELVES_INSTALLED,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=2760,
            cost=3,
            booted=True,
            fabric=True,
        ),
        _state(
            step=10,
            phase="steady",
            label="Steady state — both budgets still cover every core",
            description=L(
                novice=(
                    "An hour later the job is still running on every core, "
                    "and the counters tell the same story. Cores online, "
                    "36,864, equals what the rack can pay for. The power "
                    "drawn is still under what the shelves can give. The "
                    "liquid heat and the air heat still add up exactly to "
                    "the power going in. That is the whole idea of this "
                    "machine: with no graphics chips, what you are buying "
                    "is cores, and the number you actually get from a rack "
                    "is set by its power shelves and its plumbing as much "
                    "as by how many sleds fit. Remember that Dell has not "
                    "published how many sleds fit; this model borrowed 72 "
                    "from the previous version."
                ),
                plain=(
                    "An hour on, at steady full load, nothing has moved: "
                    "36,864 cores online and supported, about 108 kW "
                    "against 132 kW usable, a 10 °C coolant rise, and a "
                    "ledger that still closes, liquid plus air equal to "
                    "the load. Cores per rack is a budget set by shelves "
                    "and coolant as well as by slots. The node count is "
                    "the M7725's; Dell has not published the M9825's."
                ),
                standard=(
                    "An hour into the job, at steady full load, every "
                    "check still holds: cores online equals cores "
                    "supported at 36,864, the load sits 24 kW under the "
                    "shelves' N+1 capacity, the coolant rise is about "
                    "10 °C of an allowed 12, and heat into the cold plates "
                    "plus heat left in air equals the load exactly. That "
                    "is the platform's argument in one sentence: without "
                    "GPUs the product is cores, and cores per rack is "
                    "whatever the slots, the shelves and the coolant can "
                    "all carry at once. Dell announced the M9825 on May "
                    "19, 2026 and said it would be available in the second "
                    "half of 2026; its nodes per rack, and so its cores "
                    "per rack, are not published, and the numbers here are "
                    "illustrative."
                ),
                technical=(
                    "Steady at ~108 kW: coresOnline == coresSupported == "
                    "36,864; headroom 24 kW; ΔT ≈ 10.0 °C; liquidWatts + "
                    "airWatts == itWatts on every step. Nodes per rack "
                    "assumed (M7725 geometry). Announced 2026-05-19, "
                    "2H 2026 (Dell). Illustrative values."
                ),
                expert=(
                    "Steady ~108 kW. 36,864 online = supported. Ledger "
                    "exact. Node count assumed."
                ),
            ),
            active=_POWERED + _ALL_SLEDS,
            per_node=_FULL,
            nodes=NODES_PER_RACK,
            shelves_on=SHELVES_INSTALLED,
            flow_lpm=DESIGN_FLOW_LPM,
            elapsed=6360,
            booted=True,
            fabric=True,
        ),
    ]
