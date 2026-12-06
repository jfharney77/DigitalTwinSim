"""Pure rack-power engine for the NVIDIA Grace CPU Superchip.

``simulate()`` returns the deterministic trace of a rack with a fixed power
budget being filled with Grace nodes, and of what happens when one node's
memory fails. Same purity rule as every other twin in this repo: no FastAPI,
no IO, no timers, no randomness. The frontend owns the playback clock; each
``WattsState`` is plain data. ``cycle_cost`` marks the long stage (the module
swap) so the UI dwells on it.

The twin's claim is that the memory is on the processor module: there are no
DIMM slots, the memory draws fewer watts for the same bandwidth, and it
cannot be added to or replaced on its own. Typing ``dimmSlots = 0`` would
prove nothing, so the engine carries a small memory model that knows nothing
about Grace. It takes a slot count and a power cost per unit of bandwidth
and returns the memory's watts (``memory_watts``), what the slots could still
take (``upgradable_gb``), and what has to leave the node to cure one failed
memory device (``service_unit``). The trace runs it twice: with this
module's figures, and with the same node's memory moved into DIMM slots. The
tests feed it both.

What is sourced and what is not. NVIDIA states: 144 Arm Neoverse V2 cores as
two 72-core processors, LPDDR5X with ECC co-packaged in 240, 480 or 960 GB,
up to 1,024 GB/s at 480 GB, 500 W for the module including memory, LPDDR5X
delivering "up to 500 GB/s in only about 16W", and that this is
"approximately one fifth the power of conventional DDR5 memory". DDR5-6400's 51.2 GB/s per channel is
arithmetic on the standard (6,400 million transfers a second of 8 bytes).
Everything else here is the twin's: the rack budget, the rest-of-node watts,
the idle and standby figures, the split of the 500 W into cores and memory
(a subtraction), the DIMM sizes, the fault, the service times, and every
second on the clock. The DIMM counterfactual is a yardstick, not an x86
product: it keeps the cores identical so that the only thing that differs
is where the memory is. NVIDIA's separate claim of twice the performance per
watt against x86 servers is a claim about the whole processor and is not
modelled.

The fault is the twin's scenario, and NVIDIA's own datasheet argues against
its premise: it says the co-packaged memory "employs a novel provisioning and
error-detection technique, which eliminates the need to service or replace
failed memory in the field". The fault and swap steps say so at every reading
level. What the model computes is narrower and survives that: if memory ever
does have to leave a node with no slots, the unit that leaves is the module.
"""

from __future__ import annotations

from .leveling import L
from .models import WattsState

FANS = [f"fan-{i}" for i in range(1, 7)]
CPUS = ["cpu-a", "cpu-b"]
MEMS = ["mem-a-1", "mem-a-2", "mem-b-1", "mem-b-2"]
C2C = "c2c"
PSUS = ["psu-1", "psu-2"]
RISERS = ["riser-1", "riser-2"]
MODULE = [*CPUS, C2C, *MEMS]
RACK = ["rack-feed", "rack-nodes"]

# --- the module (NVIDIA's figures) -----------------------------------------
CPUS_PER_MODULE = 2
CORES_PER_CPU = 72
CORES = CPUS_PER_MODULE * CORES_PER_CPU
#: NVIDIA: "500 W TDP with memory".
MODULE_WATTS = 500
#: NVIDIA: LPDDR5X delivers "up to 500 GB/s in only about 16W". One figure per
#: processor; the module has two processors.
LPDDR_GBPS_PER_CPU = 500
LPDDR_WATTS_PER_CPU = 16
#: The 480 GB option, the largest at which NVIDIA lists the full bandwidth
#: (up to 1,024 GB/s; the 960 GB option is listed at up to 768 GB/s).
MEMORY_GB = 480
#: DIMM slots on a Grace node. tests/test_engine.py checks this against the
#: anatomy, which has no slot to count.
DIMM_SLOTS = 0

# --- derived costs, in milliwatts per GB/s of bandwidth --------------------
LPDDR_MW_PER_GBPS = LPDDR_WATTS_PER_CPU * 1000 // LPDDR_GBPS_PER_CPU
#: NVIDIA's product page: LPDDR5X at "approximately one fifth the power of
#: conventional DDR5 memory". Its 2023 architecture post says one-eighth per GB/s against
#: eight-channel DDR5; the twin uses the smaller advantage.
DDR5_POWER_RATIO = 5
DDR5_MW_PER_GBPS = DDR5_POWER_RATIO * LPDDR_MW_PER_GBPS
#: The bandwidth both nodes deliver at full load: the figure NVIDIA's watts
#: are attached to, for two processors.
BANDWIDTH_GBPS = CPUS_PER_MODULE * LPDDR_GBPS_PER_CPU

# --- the DIMM counterfactual -------------------------------------------------
#: One DDR5-6400 channel: 6,400 MT/s x 8 bytes = 51.2 GB/s. In tenths.
DDR5_CHANNEL_GBPS_X10 = 512
#: Illustrative modules: the size that makes the fitted capacity equal, and
#: the largest registered module the slot could take instead.
CF_DIMM_GB = 24
CF_MAX_DIMM_GB = 256

# --- the rest of the node and the rack (all illustrative) ------------------
REST_WATTS = {"absent": 0, "off": 0, "standby": 10, "idle": 60, "load": 100}
IDLE_CORES_WATTS = 90
#: Memory at idle draws this fraction of its full-bandwidth watts.
IDLE_MEMORY_DIVISOR = 4
BUDGET_WATTS = 20_000
#: Minutes a node is out of service to cure one failed memory device.
MODULE_SWAP_MINUTES = 120
DIMM_SWAP_MINUTES = 20


def memory_watts(gbps: int, mw_per_gbps: int) -> int:
    """Watts the memory draws to deliver ``gbps`` of bandwidth."""
    return gbps * mw_per_gbps // 1000


def dimm_slots_needed(gbps: int) -> int:
    """DDR5-6400 channels, one DIMM each, needed to reach ``gbps``."""
    return -(-gbps * 10 // DDR5_CHANNEL_GBPS_X10)


def upgradable_gb(slots: int, fitted_gb: int, max_per_slot_gb: int) -> int:
    """Memory that could still be added in the field: what the slots could
    hold at most, less what is fitted. With no slots there is nothing."""
    return max(slots * max_per_slot_gb - fitted_gb, 0)


def service_unit(slots: int, fitted_gb: int, cores: int) -> tuple[int, int]:
    """(GB of memory, processor cores) that leave the node to cure one failed
    memory device. With slots, one module's worth of memory and no cores.
    With none, the memory is part of the processor module, and all of it
    goes, with every core beside it."""
    if slots == 0:
        return fitted_gb, cores
    return fitted_gb // slots, 0


def node_ledger(power: str, mw_per_gbps: int) -> tuple[int, int, int]:
    """(cores, memory, rest) watts for one node in a given power state.

    The cores are the same in both ledgers: at full load they draw NVIDIA's
    500 W module figure less the LPDDR5X watts NVIDIA quotes."""
    full_memory = memory_watts(BANDWIDTH_GBPS, mw_per_gbps)
    rest = REST_WATTS[power]
    if power == "load":
        cores = MODULE_WATTS - memory_watts(BANDWIDTH_GBPS, LPDDR_MW_PER_GBPS)
        return cores, full_memory, rest
    if power == "idle":
        return IDLE_CORES_WATTS, full_memory // IDLE_MEMORY_DIVISOR, rest
    return 0, 0, rest


def full_node_watts(mw_per_gbps: int) -> int:
    return sum(node_ledger("load", mw_per_gbps))


def nodes_within_budget(budget_watts: int, node_watts: int) -> int:
    """The largest node count whose full-load draw fits the budget."""
    return budget_watts // node_watts


def rack_watts(focus_watts: int, others_at_load: int, node_watts: int) -> int:
    """The node in focus plus every other racked node at full load."""
    return focus_watts + others_at_load * node_watts


CF_DIMM_SLOTS = dimm_slots_needed(BANDWIDTH_GBPS)
NODE_WATTS = full_node_watts(LPDDR_MW_PER_GBPS)
CF_NODE_WATTS = full_node_watts(DDR5_MW_PER_GBPS)
NODES = nodes_within_budget(BUDGET_WATTS, NODE_WATTS)
CF_NODES = nodes_within_budget(BUDGET_WATTS, CF_NODE_WATTS)


def _state(
    *,
    power: str,
    filled: bool = False,
    measured: bool = False,
    memory_online: bool = False,
    swapped: bool = False,
    **fields,
) -> WattsState:
    """One step. ``power`` is the focus node's state; ``filled`` says whether
    the rest of the rack is present and at load."""
    cores, memory, rest = node_ledger(power, LPDDR_MW_PER_GBPS)
    cf_cores, cf_memory, cf_rest = node_ledger(power, DDR5_MW_PER_GBPS)
    node = cores + memory + rest
    cf_node = cf_cores + cf_memory + cf_rest
    focus_online = 1 if power == "load" else 0
    racked = 0 if power == "absent" else (NODES if filled else 1)
    others = NODES - 1 if filled else 0
    cf_others = CF_NODES - 1 if filled else 0
    total = rack_watts(node, others, NODE_WATTS)
    replaced = service_unit(DIMM_SLOTS, MEMORY_GB, CORES) if swapped else (0, 0)
    cf_replaced = service_unit(CF_DIMM_SLOTS, MEMORY_GB, CORES) if swapped else (0, 0)
    return WattsState(
        budget_watts=BUDGET_WATTS,
        nodes_racked=racked,
        nodes_online=others + focus_online,
        rack_watts=total,
        headroom_watts=BUDGET_WATTS - total,
        nodes_within_budget=NODES if measured else 0,
        cores_within_budget=NODES * CORES if measured else 0,
        cores_watts=cores,
        memory_watts=memory,
        rest_watts=rest,
        node_watts=node,
        memory_bandwidth_gbps=BANDWIDTH_GBPS if memory_online else 0,
        memory_on_module_gb=0 if power == "absent" else MEMORY_GB,
        dimm_slots=DIMM_SLOTS,
        memory_upgradable_gb=upgradable_gb(DIMM_SLOTS, MEMORY_GB, CF_MAX_DIMM_GB),
        memory_replaced_gb=replaced[0],
        cores_replaced_with_memory=replaced[1],
        cf_dimm_slots=CF_DIMM_SLOTS,
        cf_memory_watts=cf_memory,
        cf_node_watts=cf_node,
        cf_nodes_online=cf_others + focus_online,
        cf_rack_watts=rack_watts(cf_node, cf_others, CF_NODE_WATTS),
        cf_nodes_within_budget=CF_NODES if measured else 0,
        cf_cores_within_budget=CF_NODES * CORES if measured else 0,
        cf_memory_upgradable_gb=upgradable_gb(CF_DIMM_SLOTS, MEMORY_GB, CF_MAX_DIMM_GB),
        cf_memory_replaced_gb=cf_replaced[0],
        cf_cores_replaced_with_memory=cf_replaced[1],
        **fields,
    )


def simulate() -> list[WattsState]:
    """A rack filled with Grace nodes to its power budget, then one fault."""
    node = ["drive-bay", *FANS, *MODULE, *PSUS, *RISERS, "nic", "bmc"]
    everything = [*node, *RACK]
    return [
        _state(
            step=0,
            phase="empty",
            power="absent",
            label="An empty rack with a power budget",
            description=L(
                novice=(
                    "Start with an empty rack, the tall cabinet that "
                    "servers are bolted into, and one number: how much "
                    "electrical power the building will let this rack "
                    "draw. Here that number is 20,000 watts, a made-up but "
                    "ordinary figure. In a data centre this limit, and not "
                    "floor space, is usually what decides how many servers "
                    "you can run. So the question for any server is how "
                    "many of them fit under the limit, and that depends on "
                    "how many watts each one draws. The strip along the "
                    "bottom of the drawing is the rack. The large drawing "
                    "above it is one server, opened up, with nothing in "
                    "the rack yet. Every counter reads zero. One warning "
                    "before it starts: near the end, one server's memory "
                    "breaks and the whole processor board is replaced. "
                    "That repair is a what-if this project made up. "
                    "NVIDIA says this memory is built so that it never "
                    "needs to be repaired or replaced on site."
                ),
                plain=(
                    "The rack is empty and has a power budget of 20,000 W "
                    "(illustrative). In most data centres the budget, not "
                    "the number of rack units, is what limits how many "
                    "servers a rack can hold. The trace measures one "
                    "server's watts and then fills the rack until the "
                    "next server would break the budget. The strip at the "
                    "bottom is the rack and its feed; the drawing above "
                    "is one node, seen from the top. Nothing is racked "
                    "and every counter reads zero. The memory fault and "
                    "module swap near the end are the twin's what-if, not "
                    "a reported event: NVIDIA's datasheet says failed "
                    "memory on this module needs no service in the field."
                ),
                standard=(
                    "The rack is empty. Its power feed is budgeted at "
                    "20,000 W, an illustrative figure for an air-cooled "
                    "rack, and that budget is the fixed quantity for the "
                    "whole trace. Data-centre capacity is bought in "
                    "watts: a rack has more mounting positions than its "
                    "feed can power, so the count of servers that can run "
                    "is the budget divided by one server's draw. The "
                    "trace will measure one node, split its draw into "
                    "cores, memory and everything else, and then fill the "
                    "rack. Beside it runs a counterfactual: the same node "
                    "with its memory in DIMM (dual in-line memory module) "
                    "slots, filled against the same budget. The strip at "
                    "the bottom of the map is the rack; the floorplan "
                    "above is one node. Nothing is racked and every "
                    "counter reads zero. The memory fault and module swap "
                    "near the end are the twin's what-if, not a reported "
                    "event: NVIDIA's datasheet says failed memory on this "
                    "module needs no service in the field."
                ),
                technical=(
                    "Empty rack, 20,000 W budget (illustrative, "
                    "air-cooled class). Capacity is power-limited, so "
                    "node count = budget // full-load node watts. The "
                    "trace measures one node's ledger (cores + memory + "
                    "rest), fills the rack, and carries a same-cores "
                    "DIMM counterfactual against the same budget. "
                    "nodesRacked 0. Later fault and swap: a what-if "
                    "against NVIDIA's datasheet claim of no field memory "
                    "service."
                ),
                expert=(
                    "Empty rack, 20 kW budget (illustrative). Nothing racked. "
                    "All zero. Fault and swap later: what-if; NVIDIA claims "
                    "no field memory service."
                ),
            ),
            active_regions=[],
            elapsed_seconds=0,
        ),
        _state(
            step=1,
            phase="seat",
            power="off",
            label="The first node is racked: no memory slots to fill",
            description=L(
                novice=(
                    "The first server goes into the rack, still switched "
                    "off. Look at the middle of the drawing. On an "
                    "ordinary server you would see one or two processors "
                    "and, beside them, long rows of slots holding memory "
                    "sticks called DIMMs. Someone fits those sticks by "
                    "hand, and can pull one out later to replace it or "
                    "fit bigger ones. This server has none of that. Its "
                    "two processors and all of their memory are built "
                    "together onto one board about the size of a "
                    "paperback, which NVIDIA calls the Grace CPU "
                    "Superchip. The memory chips are fixed to that board "
                    "beside each processor at the factory. Two counters "
                    "tell the story. Memory slots: zero. Memory you could "
                    "add later: zero. The first is why this design saves "
                    "power. The second is what it costs."
                ),
                plain=(
                    "The first node is racked, with no power. Its "
                    "processor is an NVIDIA Grace CPU Superchip: one "
                    "module carrying two 72-core processors and their "
                    "memory. The memory is LPDDR5X, a low-power type "
                    "first built for phones, here with error correction, "
                    "and it is mounted on the module beside each "
                    "processor. There are no DIMM slots anywhere on the "
                    "node, so the DIMM slot count is 0, and with no slots "
                    "the memory that could be added later is also 0. The "
                    "trace fits the 480 GB option; NVIDIA also lists 240 "
                    "and 960 GB. The capacity is chosen when the module "
                    "is ordered."
                ),
                standard=(
                    "The first node is racked, unpowered. At its centre "
                    "is one NVIDIA Grace CPU Superchip: two Grace "
                    "processors of 72 Arm Neoverse V2 cores each, joined "
                    "by NVLink-C2C (NVIDIA's chip-to-chip link, 900 GB/s), "
                    "with their memory on the same module. The memory is "
                    "LPDDR5X, the low-power DRAM standard used in phones "
                    "and laptops, which NVIDIA supplies with ECC (error "
                    "correction) and describes as co-packaged. NVIDIA "
                    "lists 240, 480 and 960 GB for the Superchip; the "
                    "trace uses 480 GB. What a conventional server has "
                    "and this one lacks is the DIMM slot. dimmSlots is "
                    "the slot count the engine's memory model is given, "
                    "and it is 0 because the drawing has no slot to "
                    "count. memoryUpgradableGb is what those slots could "
                    "still take, and no slots can take nothing: 0. The "
                    "counterfactual needs 20 DDR5 slots for the same "
                    "bandwidth and could grow by 4,640 GB (illustrative "
                    "module sizes). Both zeroes come from the same "
                    "function as those two numbers."
                ),
                technical=(
                    "Node 1 racked, unpowered. Grace CPU Superchip: 2 x "
                    "72 Neoverse V2, NVLink-C2C 900 GB/s, LPDDR5X with "
                    "ECC co-packaged (NVIDIA: 240/480/960 GB; trace uses "
                    "480). dimmSlots 0 (model input, checked against the "
                    "anatomy); memoryUpgradableGb = slots x max - fitted "
                    "= 0. Counterfactual: 20 DDR5-6400 channels for the "
                    "same bandwidth, 4,640 GB of headroom (illustrative "
                    "24 GB fitted, 256 GB maximum per slot)."
                ),
                expert="Node racked, off. Memory co-packaged: dimmSlots 0, upgradable 0 (computed). CF: 20 slots.",
            ),
            active_regions=["rack-nodes"],
            elapsed_seconds=600,
        ),
        _state(
            step=2,
            phase="standby",
            power="standby",
            label="AC applied: the management controller wakes",
            description=L(
                novice=(
                    "The power cords go in. Every server has a small "
                    "separate computer inside whose job is to watch over "
                    "the main one and let an administrator reach it over "
                    "the network. It runs whenever the server is plugged "
                    "in, even when the server is switched off. It wakes "
                    "now, while the processors and memory stay dark. The "
                    "rack is drawing about 10 watts, an illustrative "
                    "figure. From here on, three numbers are always "
                    "shown for this server: watts used by the processor "
                    "cores, watts used by the memory, and watts used by "
                    "everything else. They always add up to the server's "
                    "total. Right now the first two are zero."
                ),
                plain=(
                    "AC is applied. The power supplies' standby outputs "
                    "come up and the baseboard management controller "
                    "(BMC) boots; the module has no power yet. The node "
                    "draws about 10 W (illustrative), all of it in the "
                    "'rest' column of the ledger. The ledger has three "
                    "columns, cores, memory and rest, and their sum is "
                    "the node's draw on every step."
                ),
                standard=(
                    "AC is applied and the supplies' standby outputs "
                    "come up. The baseboard management controller, the "
                    "small independent computer that monitors and powers "
                    "the node, boots on standby power while the main "
                    "rails stay off. The node draws about 10 W "
                    "(illustrative). This is the first step with a "
                    "non-zero ledger. The engine splits every node's "
                    "draw into coresWatts, memoryWatts and restWatts, "
                    "and nodeWatts is their sum on every step, with no "
                    "tolerance; here it is 0 + 0 + 10. The rack ledger "
                    "sits on top: rackWatts is this node plus every "
                    "other racked node, and it never exceeds the budget."
                ),
                technical=(
                    "Standby rail up, BMC boots, module dark. Ledger: "
                    "cores 0 + memory 0 + rest 10 = 10 W (illustrative). "
                    "nodeWatts is the exact sum on every step; rackWatts "
                    "is this node plus the others and is bounded by the "
                    "budget."
                ),
                expert="Standby: BMC only, 0 + 0 + 10 W (illustrative). Module dark.",
            ),
            active_regions=[*PSUS, "bmc", *RACK],
            elapsed_seconds=660,
        ),
        _state(
            step=3,
            phase="poweron",
            power="idle",
            memory_online=True,
            label="Main rails up: both processors and their memory come online",
            description=L(
                novice=(
                    "The server is switched on. The fans start, both "
                    "processors wake, and the memory comes up with them. "
                    "On an ordinary server the start-up software now has "
                    "to find out what memory someone fitted: how many "
                    "sticks, what size, in which slots. Here there is "
                    "nothing to find out. The memory was fixed to the "
                    "board at the factory and is always the same. The "
                    "server is idling, with no work to do, and draws "
                    "about 158 watts: 90 for the cores, 8 for the "
                    "memory, 60 for the fans and everything else. Those "
                    "three figures are illustrative. The comparison "
                    "server, the same machine with its memory on sticks, "
                    "idles at about 190 watts by the same sums, because "
                    "its memory draws 40 watts instead of 8."
                ),
                plain=(
                    "The main rails come up. Both processors leave "
                    "reset, the link between them trains, and the memory "
                    "is initialized. A DIMM-based server would read each "
                    "module's identity chip to learn what is fitted; "
                    "here the memory configuration is fixed at "
                    "manufacture. At idle the node draws 158 W: cores "
                    "90, memory 8, rest 60 (all illustrative). The DIMM "
                    "counterfactual idles at 190 W, with 40 W of memory. "
                    "Memory bandwidth online is 1,000 GB/s, twice "
                    "NVIDIA's per-processor figure of up to 500 GB/s."
                ),
                standard=(
                    "The main rails come up, the fans start, and both "
                    "Grace processors leave reset. NVLink-C2C trains "
                    "between them and the LPDDR5X is initialized. On a "
                    "DIMM-based server the firmware would first read "
                    "each module's serial-presence-detect chip to learn "
                    "what somebody fitted, then train each slot. Here "
                    "the population is not discovered; it is a property "
                    "of the part. memoryBandwidthGbps goes to 1,000: "
                    "NVIDIA quotes up to 500 GB/s per processor, and up "
                    "to 1,024 GB/s for the 480 GB Superchip. At idle the "
                    "ledger reads cores 90 + memory 8 + rest 60 = 158 W "
                    "(illustrative idle figures; NVIDIA publishes none). "
                    "The counterfactual idles at 90 + 40 + 60 = 190 W. "
                    "The memory column already differs by the factor of "
                    "five that NVIDIA claims for LPDDR5X against "
                    "conventional DDR5."
                ),
                technical=(
                    "Main rails, both CPUs out of reset, NVLink-C2C and "
                    "LPDDR5X initialized; no SPD discovery, the "
                    "population is fixed. memoryBandwidthGbps 1,000 (2 x "
                    "NVIDIA's 500). Idle ledger 90 + 8 + 60 = 158 W; "
                    "counterfactual 90 + 40 + 60 = 190 W (idle figures "
                    "illustrative; the 5x memory ratio is NVIDIA's "
                    "claim)."
                ),
                expert="Rails up, 2 CPUs + LPDDR5X online. Idle 90 + 8 + 60 = 158 W (illustrative). CF 190 W.",
            ),
            active_regions=[*PSUS, "bmc", *MODULE, *FANS, *RACK],
            elapsed_seconds=720,
        ),
        _state(
            step=4,
            phase="load",
            power="load",
            memory_online=True,
            measured=True,
            label="Full load: the memory is on the module and draws 32 W",
            description=L(
                novice=(
                    "Now the server is given all the work it can do. "
                    "NVIDIA says the whole module, both processors and "
                    "their memory together, draws 500 watts flat out. "
                    "NVIDIA also says this kind of memory moves up to "
                    "500 gigabytes of data a second for about 16 watts. "
                    "There are two processors, so that is 32 watts of "
                    "memory, which leaves 468 for the cores. Add 100 "
                    "for fans, network card and the rest, an "
                    "illustrative figure, and the server draws 600 "
                    "watts. Now the comparison. Take the same server and "
                    "move its memory onto ordinary sticks. NVIDIA says "
                    "its memory uses about one-fifth of the power of "
                    "that ordinary kind, so the sticks would draw 160 "
                    "watts for the same speed, and the server 728. "
                    "Nothing else was changed. The 128 watts between "
                    "the two servers is entirely where the memory is. "
                    "The one-fifth is NVIDIA's claim. The sums are this "
                    "simulation's."
                ),
                plain=(
                    "At full load the ledger is cores 468 + memory 32 + "
                    "rest 100 = 600 W. The module's 500 W is NVIDIA's "
                    "figure for processors and memory together. The 32 W "
                    "is NVIDIA's 'about 16 W' for up to 500 GB/s of "
                    "LPDDR5X, counted once per processor; the 468 W is "
                    "the subtraction, and the 100 W for the rest of the "
                    "node is illustrative. The counterfactual keeps the "
                    "cores and the rest and moves the memory to DIMMs. "
                    "At NVIDIA's claimed ratio of five, the same 1,000 "
                    "GB/s costs 160 W, and the node draws 728 W. DIMM "
                    "slots: 0 here, 20 there. The budget now gives 33 "
                    "Grace nodes against 27."
                ),
                standard=(
                    "The node is driven to full load and the ledger "
                    "settles at coresWatts 468 + memoryWatts 32 + "
                    "restWatts 100 = nodeWatts 600. Where each figure "
                    "comes from matters. The module's 500 W, memory "
                    "included, is NVIDIA's. NVIDIA also states that "
                    "LPDDR5X delivers up to 500 GB/s in about 16 W, "
                    "which the engine turns into a cost of 32 mW per "
                    "GB/s and charges for 1,000 GB/s across the two "
                    "processors: 32 W. The cores' 468 W is 500 less "
                    "that, a subtraction NVIDIA does not publish. The "
                    "100 W for fans, network card, drives and conversion "
                    "loss is illustrative. The counterfactual runs the "
                    "same function with one input changed. NVIDIA says "
                    "LPDDR5X needs about one-fifth the power of "
                    "conventional DDR5, so DIMM memory is charged 160 "
                    "mW per GB/s: 160 W for the same bandwidth, in 20 "
                    "DDR5-6400 slots, and 728 W for the node. Cores and "
                    "rest are identical by construction, so the 128 W "
                    "difference is the memory's position and nothing "
                    "else. With the node measured, the budget is "
                    "divided: 20,000 // 600 = 33 nodes, against 27 for "
                    "the counterfactual. The ratio is NVIDIA's claim; "
                    "the arithmetic on it is illustrative."
                ),
                technical=(
                    "Full load: 468 + 32 + 100 = 600 W. Module 500 W "
                    "with memory (NVIDIA). Memory: 16 W per 500 GB/s "
                    "(NVIDIA) = 32 mW per GB/s x 1,000 GB/s = 32 W; "
                    "cores = 500 - 32 (the twin's subtraction); rest "
                    "100 W illustrative. Counterfactual, same function "
                    "at NVIDIA's claimed 5x: 160 mW per GB/s, 160 W in "
                    "20 DDR5-6400 slots, 728 W. nodesWithinBudget "
                    "20,000 // 600 = 33; counterfactual 27. Arithmetic "
                    "illustrative."
                ),
                expert="Load: 468 + 32 + 100 = 600 W. DIMM CF at NVIDIA's 5x: 160 W memory, 728 W. 33 vs 27 nodes (illustrative).",
            ),
            active_regions=everything,
            elapsed_seconds=1_020,
        ),
        _state(
            step=5,
            phase="fill",
            power="load",
            filled=True,
            memory_online=True,
            measured=True,
            label="The rack is filled: 33 nodes inside 20,000 W",
            description=L(
                novice=(
                    "More servers are added, one after another, each "
                    "one the same as the first and each drawing 600 "
                    "watts when busy. The rack stops at 33 servers, "
                    "which together draw 19,800 watts. That is 4,752 "
                    "processor cores under a 20,000-watt limit. The "
                    "comparison rack, filled with the version that "
                    "keeps its memory on sticks, stops at 27 servers "
                    "and 3,888 cores, because each of those draws 728 "
                    "watts. Same limit, same cores per server, six "
                    "fewer servers. Add up only the memory: 1,056 watts "
                    "across this whole rack, against 4,320 watts in the "
                    "comparison. Every watt the memory does not take is "
                    "a watt left for cores. The rack size and the "
                    "per-server figures are illustrative, and the "
                    "one-fifth memory ratio they rest on is NVIDIA's "
                    "claim."
                ),
                plain=(
                    "Nodes are added until the budget is used. The rack "
                    "holds 33 Grace nodes at 600 W each: 19,800 W, with "
                    "200 W of headroom, and 4,752 cores. The DIMM "
                    "counterfactual holds 27 nodes at 728 W: 19,656 W "
                    "and 3,888 cores. That is 864 more cores, about 22% "
                    "more, from the same feed. Memory across the rack "
                    "draws 1,056 W here and 4,320 W there. The node "
                    "counts follow from the illustrative budget and "
                    "rest-of-node figure and from NVIDIA's claimed "
                    "memory ratio."
                ),
                standard=(
                    "The remaining nodes are racked and brought to "
                    "load. nodesRacked reaches 33 and rackWatts reaches "
                    "33 x 600 = 19,800, leaving 200 W of headroom under "
                    "the 20,000 W budget. The counterfactual rack stops "
                    "at 27 nodes: 27 x 728 = 19,656 W. Both racks have "
                    "spare mounting positions; the feed is what stopped "
                    "them. In cores that is 4,752 against 3,888, 864 "
                    "more from the same budget, about 22%. The whole "
                    "difference is in one column of the ledger. "
                    "Rack-wide, memory draws 33 x 32 = 1,056 W here and "
                    "27 x 160 = 4,320 W in the counterfactual, which is "
                    "the power of five and a half more nodes. This is "
                    "narrower than NVIDIA's headline claim of twice the "
                    "performance per watt against x86 servers, which "
                    "concerns the whole processor and is not modelled; "
                    "the twin holds the cores equal and moves only the "
                    "memory. The budget, the 100 W rest-of-node figure "
                    "and therefore the node counts are illustrative."
                ),
                technical=(
                    "Filled: 33 x 600 = 19,800 W, headroom 200 W, 4,752 "
                    "cores. Counterfactual 27 x 728 = 19,656 W, 3,888 "
                    "cores: 864 fewer (22%). Rack memory watts 1,056 vs "
                    "4,320. Power-limited in both cases, not "
                    "space-limited. Cores held equal; NVIDIA's 2x "
                    "perf/W claim against x86 is not modelled. Budget "
                    "and rest watts illustrative."
                ),
                expert="33 x 600 = 19,800 W, 4,752 cores. CF 27 x 728, 3,888 cores. Memory 1,056 vs 4,320 W (illustrative).",
            ),
            active_regions=everything,
            elapsed_seconds=10_620,
        ),
        _state(
            step=6,
            phase="budget",
            power="load",
            filled=True,
            memory_online=True,
            measured=True,
            label="A 34th node is refused: 20,400 W would not fit",
            description=L(
                novice=(
                    "There is still empty space in the rack, so why not "
                    "add one more server? Because 34 servers at 600 "
                    "watts each is 20,400 watts, and the limit is "
                    "20,000. The building's wiring and breakers were "
                    "sized for that limit, and going over it risks "
                    "tripping a breaker and losing the whole rack. So "
                    "the 34th server stays in its box and the count "
                    "holds at 33, with 200 watts to spare. This is the "
                    "rule the whole simulation obeys at every step: "
                    "servers times watts must not be more than the "
                    "limit. All of these figures are illustrative."
                ),
                plain=(
                    "The rack has free positions, but a 34th node would "
                    "take the draw to 34 x 600 = 20,400 W, over the "
                    "20,000 W budget, so it is not racked. The count "
                    "stays at 33 and the headroom at 200 W. The "
                    "counterfactual's 28th node would reach 20,384 W "
                    "and is refused the same way. The constraint, nodes "
                    "times watts no greater than the budget, holds on "
                    "every step of the trace. Figures illustrative."
                ),
                standard=(
                    "A 34th node is offered and refused. The rack has "
                    "the space, but 34 x 600 = 20,400 W exceeds the "
                    "20,000 W budget, and a feed is sized with its "
                    "breakers and upstream distribution to a figure "
                    "that is not negotiable at the rack. nodesRacked "
                    "stays at 33 and headroomWatts at 200. The "
                    "counterfactual is bound the same way: a 28th DIMM "
                    "node would draw 20,384 W. The tests assert the "
                    "inequality directly, rackWatts <= budgetWatts on "
                    "every step, and assert that nodesWithinBudget is "
                    "the largest count that satisfies it, so one more "
                    "node always breaks it. The 200 W left over is not "
                    "enough for anything, which is the ordinary state "
                    "of a power-limited rack. All figures illustrative."
                ),
                technical=(
                    "34 x 600 = 20,400 W > 20,000 W: refused. "
                    "nodesRacked 33, headroom 200 W. Counterfactual: "
                    "28 x 728 = 20,384 W, refused. rackWatts <= "
                    "budgetWatts asserted per step; nodesWithinBudget "
                    "asserted maximal. Illustrative."
                ),
                expert="34th node = 20,400 W > budget; refused. 33 nodes, 200 W headroom (illustrative).",
            ),
            active_regions=everything,
            elapsed_seconds=10_680,
        ),
        _state(
            step=7,
            phase="fault",
            power="standby",
            filled=True,
            measured=True,
            label="One node's memory fails and the node is drained",
            description=L(
                novice=(
                    "Some time later, something goes wrong in the first "
                    "server. One of its memory chips starts making "
                    "mistakes. Server memory checks itself as it works "
                    "and quietly repairs small errors, and this memory "
                    "does that too. But this fault is too big to "
                    "repair, and data can no longer be trusted. The "
                    "administrator moves the server's work elsewhere "
                    "and shuts it down to its 10-watt standby state. "
                    "The rack now has 32 servers working and draws "
                    "19,210 watts. This step needs a warning. NVIDIA's "
                    "datasheet says this memory is built with spare "
                    "capacity and error checking so that failed memory "
                    "does not need to be serviced or replaced on site. "
                    "The story here is the case where that is not "
                    "enough. NVIDIA does not describe that case, so the "
                    "fault and its timing are made up for the "
                    "simulation and the figures are illustrative."
                ),
                plain=(
                    "Later, the node in focus logs memory errors that "
                    "its error correction cannot fix. ECC corrects "
                    "small errors silently; in this trace the errors "
                    "persist and the operator decides the memory has to "
                    "come out. The node's work is moved off and it is "
                    "powered down to standby. Nodes online falls to 32 "
                    "and the rack draws 19,210 W. The counterfactual "
                    "rack has the same fault in one DIMM and drains one "
                    "node too. NVIDIA's datasheet says the opposite of "
                    "this step's premise: that the co-packaged memory's "
                    "provisioning and error detection remove the need "
                    "to service or replace failed memory in the field. "
                    "The fault is illustrative, the case that claim "
                    "does not cover, and not a reported failure rate."
                ),
                standard=(
                    "Some time into service the node in focus begins "
                    "logging uncorrectable memory errors. Grace's "
                    "LPDDR5X carries ECC, which NVIDIA describes as "
                    "giving server-class reliability, and ECC corrects "
                    "the errors it can and reports the ones it cannot. "
                    "NVIDIA's datasheet goes further and contradicts "
                    "the premise of this step: it says the co-packaged "
                    "memory uses a provisioning and error-detection "
                    "technique that eliminates the need to service or "
                    "replace failed memory in the field. The trace "
                    "takes the case that claim does not cover, a fault "
                    "the module cannot absorb, and NVIDIA does not "
                    "describe that case. Here the operator decides the "
                    "memory has to come out. The scheduler drains the "
                    "node and it is "
                    "powered down to standby: nodesOnline falls to 32 "
                    "and rackWatts to 32 x 600 + 10 = 19,210. The "
                    "counterfactual rack is given the identical fault, "
                    "one failed memory device in one node, and drains "
                    "one of its 27. Up to this point the two racks have "
                    "behaved alike apart from their watts. They part at "
                    "the next step, when someone opens the node. The "
                    "fault and its timing are illustrative; the twin "
                    "quotes no failure rate for either kind of memory "
                    "because it read none it could source."
                ),
                technical=(
                    "Focus node logs uncorrectable ECC errors; drained "
                    "and dropped to standby. nodesOnline 32, rackWatts "
                    "32 x 600 + 10 = 19,210. Counterfactual: same "
                    "single-device fault, 26 online. NVIDIA's datasheet "
                    "says provisioning and error detection eliminate "
                    "the need to service or replace failed memory in "
                    "the field; this is the case it does not cover. "
                    "Fault and timing illustrative; no failure rate is "
                    "claimed for LPDDR5X or DDR5."
                ),
                expert="Uncorrectable memory errors on one node; drained. 32 online, 19,210 W (illustrative; NVIDIA's datasheet says field memory service is not needed).",
            ),
            active_regions=[*PSUS, "bmc", *RACK],
            elapsed_seconds=97_080,
        ),
        _state(
            step=8,
            phase="swap",
            power="off",
            filled=True,
            measured=True,
            swapped=True,
            service_minutes=MODULE_SWAP_MINUTES,
            cf_service_minutes=DIMM_SWAP_MINUTES,
            label="The fix is the whole module: 480 GB and 144 cores leave together",
            description=L(
                novice=(
                    "A technician opens the server. On the comparison "
                    "server this is a small job. Find the bad memory "
                    "stick, unclip it, push in a new one, close the "
                    "lid: one stick of 24 gigabytes replaced, no "
                    "processor touched, perhaps twenty minutes. Here "
                    "there is no stick to unclip. The memory chips are "
                    "fixed to the same board as the two processors, so "
                    "the smallest part that can be changed is that "
                    "whole board. The cooler comes off, the board comes "
                    "out with all 480 gigabytes of memory and all 144 "
                    "processor cores on it, a new one goes in, and the "
                    "server is tested again. Call it two hours. This is "
                    "the slowest step in the simulation, and it is the "
                    "price of the power saved earlier. The times are "
                    "illustrative. NVIDIA's datasheet says this memory "
                    "is designed so that it never needs repair on "
                    "site, and NVIDIA has not published a repair "
                    "procedure in anything this project read. So the "
                    "steps described are a reasoned guess, from how "
                    "the part is built, at what happens if a repair is "
                    "needed anyway."
                ),
                plain=(
                    "The node is opened. With DIMMs the fix is one "
                    "module: the counterfactual replaces 24 GB of "
                    "memory and no cores, in about 20 minutes "
                    "(illustrative). On the Grace node the memory is "
                    "part of the processor module, so the replaceable "
                    "unit is the Superchip itself: 480 GB of memory and "
                    "144 cores leave together, most of them healthy. "
                    "The trace allows 120 minutes (illustrative) for "
                    "removing the cooling, changing the module and "
                    "re-testing. This is the longest stage and the cost "
                    "of having no slots. NVIDIA's datasheet says the "
                    "memory's provisioning and error detection "
                    "eliminate the need to service or replace failed "
                    "memory in the field, and NVIDIA publishes no field "
                    "procedure in the sources read; this sequence is "
                    "the twin's reading of what a co-packaged part "
                    "costs if it has to be serviced anyway."
                ),
                standard=(
                    "The node is powered off and opened, and here the "
                    "two racks stop behaving alike. The engine asks its "
                    "memory model what has to leave a node to cure one "
                    "failed memory device. Given 20 slots, it answers "
                    "one slot's worth: the counterfactual replaces 24 "
                    "GB and no cores, and a DIMM is swapped without "
                    "tools in about 20 minutes. Given 0 slots, it "
                    "answers everything on the module: "
                    "memoryReplacedGb is 480 and "
                    "coresReplacedWithMemory is 144. The memory is "
                    "co-packaged with the processors, so the smallest "
                    "unit a technician can exchange is the Superchip, "
                    "or in some servers the board it is fixed to, and "
                    "two working processors go back to the depot with "
                    "one bad memory device. The trace allows 120 "
                    "minutes for it: cooling off, module out, module "
                    "in, cooling on, re-test. This is the unique "
                    "longest stage, and the playback dwells here "
                    "because it is the honest cost of the idea. The "
                    "service times are illustrative, and the procedure "
                    "is the twin's reading of the hardware: NVIDIA says "
                    "the memory is co-packaged and lists no memory "
                    "slot, but publishes no field-replacement procedure "
                    "in the sources this twin read. What NVIDIA does "
                    "publish points the other way. Its datasheet says "
                    "the co-packaged memory's provisioning and "
                    "error-detection technique eliminates the need to "
                    "service or replace failed memory in the field, so "
                    "by NVIDIA's account this step should be rare or "
                    "absent; the twin could not check that claim and "
                    "shows what the layout costs when it does not "
                    "hold. rackWatts is 32 x "
                    "600 = 19,200 while the node is dark."
                ),
                technical=(
                    "Node off, opened. service_unit(slots, fitted, "
                    "cores): 20 slots gives (24 GB, 0 cores), ~20 min; "
                    "0 slots gives (480 GB, 144 cores), ~120 min, the "
                    "whole Superchip or its board. Max cycleCost. "
                    "rackWatts 32 x 600 = 19,200. Times illustrative; "
                    "the procedure is the twin's reading, since NVIDIA "
                    "publishes none in the sources read and its "
                    "datasheet says memory provisioning and error "
                    "detection eliminate the need for field memory "
                    "service."
                ),
                expert="Replaceable unit is the module: 480 GB + 144 cores for one bad device, ~120 min (illustrative; twin's reading, NVIDIA's datasheet says no field memory service is needed). CF: one 24 GB DIMM.",
            ),
            active_regions=RACK,
            elapsed_seconds=104_280,
            cycle_cost=6,
        ),
        _state(
            step=9,
            phase="steady",
            power="load",
            filled=True,
            memory_online=True,
            measured=True,
            swapped=True,
            service_minutes=MODULE_SWAP_MINUTES,
            cf_service_minutes=DIMM_SWAP_MINUTES,
            label="Back to 33 nodes; the memory fitted is the memory for life",
            description=L(
                novice=(
                    "The repaired server is back at work and the rack "
                    "is at 33 servers and 19,800 watts again. One last "
                    "difference remains. Suppose next year's programs "
                    "need more memory. On the comparison server you "
                    "would buy bigger sticks and fit them: its slots "
                    "could take 4,640 gigabytes more. On this server "
                    "the answer is zero. The memory it was built with "
                    "is the memory it has for life, so the amount has "
                    "to be chosen correctly on the day it is ordered. "
                    "That is the trade this design makes: less power "
                    "for memory, and so more servers under the same "
                    "limit, in exchange for memory that cannot be added "
                    "to or repaired on its own. NVIDIA's next "
                    "processor, called Vera, changes the trade. It "
                    "keeps the same low-power kind of memory but puts "
                    "it on small modules that NVIDIA says can be "
                    "detached and replaced on site. NVIDIA said in "
                    "March 2026 that Vera was in full production, and "
                    "NVIDIA and Oracle said it was generally available "
                    "on Oracle's cloud in October 2026. The figures "
                    "in this simulation are illustrative."
                ),
                plain=(
                    "The node returns to load: 33 online, 19,800 W. "
                    "What remains is the upgrade question. The "
                    "counterfactual's 20 slots could take 4,640 GB more "
                    "(illustrative module sizes). The Grace node's "
                    "upgradable memory is 0: capacity is fixed when the "
                    "module is ordered, at 240, 480 or 960 GB. That is "
                    "the trade: fewer memory watts and more nodes "
                    "inside the budget, for memory that cannot be "
                    "added or replaced on its own. Grace's successor, "
                    "the Vera CPU, keeps LPDDR5X but carries it on "
                    "SOCAMM modules, which NVIDIA's Vera page calls "
                    "detachable and field-replaceable with upgradable "
                    "capacity. NVIDIA announced Vera as in full "
                    "production in March 2026, and NVIDIA and Oracle "
                    "announced general availability on Oracle's cloud "
                    "on October 27, 2026. Module sizes and counts here "
                    "are illustrative."
                ),
                standard=(
                    "The node is back at load and the rack at 33 nodes "
                    "and 19,800 W, where it was before the fault. Two "
                    "counters have not moved all trace and will not. "
                    "dimmSlots is 0, and memoryUpgradableGb is 0 "
                    "because of it: capacity is a property of the "
                    "module ordered, 240, 480 or 960 GB, and NVIDIA "
                    "lists the 960 GB option at lower bandwidth (up to "
                    "768 GB/s against 1,024). The counterfactual's "
                    "slots hold 4,640 GB of headroom on the "
                    "illustrative module sizes. So the ledger of the "
                    "idea has two sides, both computed by the same "
                    "model. For: 32 W of memory where DIMMs would draw "
                    "160, and 33 nodes where the budget would otherwise "
                    "hold 27. Against: nothing can be added, and a "
                    "memory fault costs the node its processors for "
                    "the length of a module swap. NVIDIA's own next "
                    "step is worth reading against this. The Vera CPU, "
                    "88 NVIDIA-designed cores with up to 1.2 TB/s of "
                    "LPDDR5X bandwidth, was announced in March 2026 as "
                    "in full production with partner systems in the "
                    "second half of the year. NVIDIA's Vera page puts "
                    "its memory on SOCAMM, which it describes as "
                    "detachable, field-replaceable modules with "
                    "upgradable capacity, and NVIDIA and Oracle "
                    "announced general availability on Oracle's cloud "
                    "on October 27, 2026. The successor keeps the "
                    "low-power memory and takes back the slot. The move "
                    "began inside Grace's own generation: ServeTheHome "
                    "photographed GB300 boards at GTC 2025 with SOCAMM "
                    "modules beside their Grace processors, so the "
                    "zero in this trace belongs to the Grace CPU "
                    "Superchip module and not to every board that "
                    "carries a Grace processor. Budget, "
                    "node counts and module sizes here are "
                    "illustrative."
                ),
                technical=(
                    "33 online, 19,800 W. dimmSlots 0 and "
                    "memoryUpgradableGb 0 on every step; counterfactual "
                    "headroom 4,640 GB (illustrative sizes). Net: 32 W "
                    "vs 160 W memory, 33 vs 27 nodes, against no field "
                    "upgrade and a whole-module service unit. Vera (88 "
                    "Olympus cores, up to 1.2 TB/s LPDDR5X; NVIDIA, "
                    "March 2026: full production, partners 2H 2026) "
                    "carries its LPDDR5X on SOCAMM, detachable and "
                    "field-replaceable per NVIDIA's Vera page, and has "
                    "been generally available on OCI since October 27, "
                    "2026 (NVIDIA and Oracle). GB300 boards already "
                    "paired Grace with SOCAMM in 2025 (ServeTheHome)."
                ),
                expert="33 nodes, 19,800 W. Upgradable 0; CF 4,640 GB (illustrative). Vera moves LPDDR5X to field-replaceable SOCAMM (NVIDIA).",
            ),
            active_regions=everything,
            elapsed_seconds=104_580,
        ),
    ]
