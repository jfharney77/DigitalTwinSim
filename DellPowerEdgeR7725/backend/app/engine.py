"""Pure memory-tiering engine for the Dell PowerEdge R7725.

``simulate()`` returns the deterministic trace of a two-socket R7725 going
from dark to running a workload larger than its 24 DIMM slots can hold. Same
purity rule as every other twin in this repo: no FastAPI, no IO, no timers,
no randomness — the frontend owns the playback clock, and each
``MemoryState`` is plain data the renderer consumes.

The one idea is **memory outside the 24 slots**. Every memory channel of
both processors already carries its one DIMM, so the board is full at 6 TB.
Dell's CXL Memory Expansion Add-In Cards put four more RDIMMs each behind a
CXL link in PCIe riser slots; firmware describes that memory separately, the
operating system brings it online as a NUMA node with no processors, and the
application runs unchanged (``application_changes`` is zero on every step,
by model constraint) with nothing swapped to disk (computed by ``place()``).

The honest counterweight is ``mean_access_ns()``: memory behind the link is
slower, so which pages sit there decides speed. After the spill the hot set
is spread by load order; the kernel's tiering then moves cold pages out and
hot pages back, and the same number of gigabytes in CXL memory costs far
less. That sorting is the long stage. It is the same shape of trade as the
Pro Max GB300 twin's HBM versus LPDDR5X: placement decides speed, not fit.

Sourced (see anatomy.py): slot and channel counts, DIMM sizes, the 6 TB
maximum, the supported CXL build (24 x 256 GB + 4 cards of 4 x 128 GB =
8,192 GB), the cards' 4,400 MT/s running speed, Dell's "up to 300 ns" idle
CXL latency, and the ~100 ns DRAM figure (Meta's TPP paper). Illustrative:
the workload, its hot set, the access split, the OS reservation, watts and
timings. The twin's reading, not Dell-documented behaviour: the Linux
tiering sequence on this card (it follows the kernel's documentation).
"""

from __future__ import annotations

from twinkit import numa

from .leveling import L
from .models import MemoryState

# --- Published figures (Dell R7725 technical guide, Rev. A05) -------------
SOCKETS = 2
CORES_PER_SOCKET = 192
CHANNELS_PER_SOCKET = 12
DIMM_SLOTS = SOCKETS * CHANNELS_PER_SOCKET  # 24, one DIMM per channel
DIMM_MODULE_GB = 256                        # the largest RDIMM Dell lists
DIMM_GB = DIMM_SLOTS * DIMM_MODULE_GB       # 6,144 GB: the "6 TB" maximum
DIMM_MTS = 6400                             # DDR5 transfers per second, millions

# Dell's larger supported CXL build: four add-in cards (two per processor),
# each carrying four 128 GB RDIMMs on an x8 link.
CXL_MODULES = 4                 # add-in cards
CXL_DIMMS_PER_MODULE = 4
CXL_DIMM_GB = 128               # 256 GB "cannot be thermally supported" on the card
CXL_GB = CXL_MODULES * CXL_DIMMS_PER_MODULE * CXL_DIMM_GB  # 2,048 GB
CXL_LANES_PER_MODULE = 8
TOTAL_GB = DIMM_GB + CXL_GB     # 8,192 GB

# --- Latency: one sourced figure per tier, used as an illustrative model --
DIMM_NS = 100   # "~100 ns" DRAM access (Maruf et al., TPP, figure 2)
CXL_NS = 300    # "Idle CXL Latency is up to 300ns" (Dell); an upper bound

# --- The illustrative workload -------------------------------------------
# An in-memory database of 7.2 TB: more than the 6 TB the slots can hold.
# A third of it is hot and takes nine accesses in ten.
OS_RESERVED_GB = 144
DIMM_USABLE_GB = DIMM_GB - OS_RESERVED_GB   # 6,000 GB
WORKLOAD_GB = 7200
HOT_GB = 2400
COLD_GB = WORKLOAD_GB - HOT_GB              # 4,800 GB
HOT_ACCESS_SHARE = 0.9

# The largest supply Dell lists is 3,200 W; this build uses a 2,400 W pair.
PSU_WATTS = 2400


def place(loaded_gb: int, dimm_capacity_gb: int, cxl_capacity_gb: int) -> tuple[int, int, int]:
    """Where ``loaded_gb`` of anonymous memory lands under the default
    policy: local DIMM memory first, then the processor-less node, and only
    then a swap device. Returns (dimm, cxl, swapped)."""
    dimm = min(loaded_gb, dimm_capacity_gb)
    cxl = min(loaded_gb - dimm, cxl_capacity_gb)
    return dimm, cxl, loaded_gb - dimm - cxl


def hot_share_of_overflow() -> float:
    """Pages arrive in load order, which knows nothing about heat, so the
    overflow is as hot as the workload is on average."""
    return HOT_GB / WORKLOAD_GB


def cxl_access_share(hot_in_cxl_gb: int, cold_in_cxl_gb: int) -> float:
    """Fraction of memory accesses that cross the CXL link, given how much
    of the hot and cold sets sit behind it. Accesses spread evenly within
    each set."""
    return (
        HOT_ACCESS_SHARE * hot_in_cxl_gb / HOT_GB
        + (1 - HOT_ACCESS_SHARE) * cold_in_cxl_gb / COLD_GB
    )


def mean_access_ns(cxl_share: float) -> int:
    """Mean memory access latency for a given share of accesses on CXL.

    Two tiers, ``twinkit.numa`` (DCI-220). Every DIMM access is counted as
    local: memory is placed on first touch, so each processor fills its own
    DIMMs. Interleaved over both sockets it would be slower; the README and
    ``tests/test_numa_question.py`` give those figures."""
    return round(numa.mean_cost(
        {numa.NEAR: 1 - cxl_share, "cxl": cxl_share},
        {numa.NEAR: numa.Tier("near", DIMM_NS), "cxl": numa.Tier("cxl", CXL_NS)},
    ))


def dimm_bandwidth_gbps(channels: int) -> float:
    """Ceiling for DDR5-6400 channels: 6,400 million transfers of 8 bytes."""
    return channels * DIMM_MTS * 8 / 1000


def cxl_bandwidth_gbps(modules: int, lanes: int = CXL_LANES_PER_MODULE) -> float:
    """Ceiling for CXL cards on PCIe Gen5 electricals: about 4 GB/s a lane
    (64 GB/s for sixteen). Dell does not state the card's PCIe generation;
    Gen5 is assumed, which is the generous case."""
    return modules * lanes * 4.0


def mixed_ceiling(share: float, dimm: float, cxl: float) -> float:
    """Peak GB/s for a program limited by bandwidth when ``share`` of its
    traffic goes to CXL and the rest to the DIMMs. Each side has to carry its
    fraction, so the first to fill sets the total:
    ``min(dimm / (1 - share), cxl / share)``. At 0 only the DIMMs are used, at
    1 only the cards. A ceiling from peak figures, never a measured speed."""
    if not 0.0 <= share <= 1.0:
        raise ValueError(f"share must be between 0 and 1, got {share}")
    if share == 0.0:
        return dimm
    if share == 1.0:
        return cxl
    return min(dimm / (1.0 - share), cxl / share)


def best_share(dimm: float, cxl: float) -> float:
    """The CXL traffic share at which both memories fill together and
    ``mixed_ceiling`` peaks, at ``dimm + cxl``."""
    return cxl / (dimm + cxl)


def _state(step: int, **kw) -> MemoryState:
    """Build a state, deriving the access figures and the swap counter from
    the placement so no step can state them independently."""
    dimm, cxl, hot = kw["resident_dimm_gb"], kw["resident_cxl_gb"], kw["hot_in_cxl_gb"]
    share = cxl_access_share(hot, cxl - hot)
    return MemoryState(
        step=step,
        swapped_to_disk_gb=place(dimm + cxl, DIMM_USABLE_GB, CXL_GB)[2],
        application_changes=0,
        cxl_access_percent=round(100 * share, 1),
        mean_access_ns=mean_access_ns(share) if dimm else 0,
        **kw,
    )


_PLATFORM = ["psus", "idrac", "fans", "epyc-cpu1", "epyc-cpu2"]
_DIMMS = ["dimms-cpu1", "dimms-cpu2"]
_NODES = ["numa-node-0", "numa-node-1", "numa-node-2"]
_CXL = ["cxl-link", "cxl-cards"]


def simulate() -> list[MemoryState]:
    """Dark to a tiered 7.2 TB workload on a 6 TB board, as pure data."""
    _, spill_cxl, _ = place(WORKLOAD_GB, DIMM_USABLE_GB, CXL_GB)
    hot_spilled = round(spill_cxl * hot_share_of_overflow())

    return [
        _state(
            0,
            phase="off",
            label="Racked and dark",
            description=L(
                novice=(
                    "The server sits in a rack, two rack units tall (about "
                    "nine centimetres), with its power cords unplugged. "
                    "Inside are two processors and 24 memory sticks, called "
                    "DIMMs, twelve beside each processor. Every one of the 24 "
                    "sockets for DIMMs is already filled with the largest "
                    "stick Dell sells for this machine, so in the ordinary "
                    "sense this server cannot take any more memory. It also "
                    "holds four plug-in cards at the back that will turn out "
                    "to matter. Nothing is running."
                ),
                plain=(
                    "A 2U PowerEdge R7725, dark. It has two AMD EPYC 9005 "
                    "processors and 24 DDR5 DIMM slots, and all 24 hold "
                    "256 GB modules: 6 TB, the most the slots can take. In "
                    "four of its PCIe slots sit Dell CXL memory expansion "
                    "cards, each carrying four more 128 GB memory modules. "
                    "Nothing is powered and every counter reads zero."
                ),
                standard=(
                    "A 2U PowerEdge R7725, racked and dark. Two AMD EPYC 9005 "
                    "processors, twelve DDR5 memory channels each, one DIMM "
                    "slot per channel: 24 slots, all filled with 256 GB "
                    "RDIMMs, which is Dell's 6 TB maximum. Four PCIe riser "
                    "slots hold Dell CXL Memory Expansion Add-In Cards, each "
                    "with four 128 GB RDIMMs (one of two CXL builds Dell's "
                    "technical guide lists). The counters read zero, and one "
                    "will stay there for the whole trace: changes made to "
                    "the application."
                ),
                technical=(
                    "R7725, dark. 2x EPYC 9005, 12 channels per socket at "
                    "1DPC, 24x 256 GB RDIMM = 6,144 GB. 4x Dell CXL add-in "
                    "card, 4x 128 GB each = 2,048 GB, two per processor on "
                    "x8 + x8 ports. All counters zero; applicationChanges is "
                    "constrained to stay there."
                ),
                expert="Dark. 24x 256 GB native, 4x CXL AIC (4x 128 GB). Counters zero.",
            ),
            active_regions=[],
            power_watts=0,
            memory_online_gb=0,
            numa_nodes=0,
            cpuless_nodes=0,
            resident_dimm_gb=0,
            resident_cxl_gb=0,
            hot_in_cxl_gb=0,
            migrated_gb=0,
            elapsed_seconds=0,
        ),
        _state(
            1,
            phase="power",
            label="AC applied — iDRAC wakes on standby power",
            description=L(
                novice=(
                    "The power cords go in. The two power supplies come "
                    "alive, but only a trickle of electricity flows, enough "
                    "to start one small computer inside the server called "
                    "iDRAC. iDRAC is a management controller: it lets an "
                    "administrator watch and control the server over the "
                    "network even when the main processors are off. The "
                    "processors, the memory and the fans are all still "
                    "asleep."
                ),
                plain=(
                    "AC power reaches the two supplies and the standby rail "
                    "comes up. That is enough for iDRAC10, the server's "
                    "management controller, to boot on its own and take "
                    "inventory. The processors, the DIMMs and the CXL cards "
                    "are unpowered, so memory online is still zero."
                ),
                standard=(
                    "AC reaches both supplies and the standby rail energizes. "
                    "iDRAC10 (the integrated Dell Remote Access Controller, "
                    "the baseboard management controller) boots by itself, "
                    "before the host, and takes hardware inventory. The "
                    "processors, DIMMs and CXL cards have no power yet. The "
                    "draw is a few tens of watts (illustrative)."
                ),
                technical=(
                    "Standby rail up; iDRAC10 boots and inventories. Host "
                    "domain unpowered: no DIMM or CXL device trained. ~30 W "
                    "(illustrative)."
                ),
                expert="Standby up, iDRAC10 booted, host dark.",
            ),
            active_regions=["psus", "idrac"],
            power_watts=30,
            memory_online_gb=0,
            numa_nodes=0,
            cpuless_nodes=0,
            resident_dimm_gb=0,
            resident_cxl_gb=0,
            hot_in_cxl_gb=0,
            migrated_gb=0,
            elapsed_seconds=90,
            cycle_cost=2,
        ),
        _state(
            2,
            phase="post",
            label="POST — 24 DIMMs train, and every slot is full",
            description=L(
                novice=(
                    "The power button is pressed. The processors wake and "
                    "the firmware, the small program that runs before the "
                    "operating system, tests and tunes each of the 24 memory "
                    "sticks. This is called training, and with this much "
                    "memory it takes minutes. When it finishes the server "
                    "has 6,144 gigabytes of memory ready. That is also the "
                    "ceiling: each processor has twelve memory lanes, each "
                    "lane takes one stick, and all 24 are in use. To get "
                    "more memory the usual way you would need a slot that "
                    "does not exist."
                ),
                plain=(
                    "The host powers on and firmware trains the 24 DDR5 "
                    "DIMMs, twelve per processor, one on each memory "
                    "channel. Memory online goes from 0 to 6,144 GB. This is "
                    "the DIMM ceiling for the R7725: each EPYC 9005 has "
                    "twelve channels, the board has one slot per channel, "
                    "and 256 GB is the largest module Dell lists. Fans are "
                    "turning now. The CXL cards have not been touched yet."
                ),
                standard=(
                    "The host powers on and firmware runs power-on self-test "
                    "(POST), the bulk of which is DDR5 training: tuning "
                    "signal timing on each of 24 channels. Memory online "
                    "goes from 0 to 6,144 GB, and that is the end of the "
                    "road for DIMM slots. An EPYC 9005 has twelve memory "
                    "channels, the R7725 gives each channel one slot, and "
                    "256 GB is the largest RDIMM in Dell's table. With 384 "
                    "cores possible in this chassis, the slots, not the "
                    "processors, are what runs out. Dell requires exactly "
                    "this state before CXL memory is allowed: the native "
                    "DIMM slots must be fully populated."
                ),
                technical=(
                    "POST: DDR5 training on 24 channels (12 per socket, "
                    "1DPC, up to 6,400 MT/s depending on CPU and "
                    "population). memoryOnlineGb 0 -> 6,144 = 24 x 256 GB, "
                    "the platform's RDIMM maximum. Dell: CXL requires fully "
                    "populated native DIMMs. CXL devices not yet enumerated."
                ),
                expert="POST: 24 channels trained, 6,144 GB online, slots exhausted.",
            ),
            active_regions=_PLATFORM + _DIMMS,
            power_watts=520,
            memory_online_gb=DIMM_GB,
            numa_nodes=0,
            cpuless_nodes=0,
            resident_dimm_gb=0,
            resident_cxl_gb=0,
            hot_in_cxl_gb=0,
            migrated_gb=0,
            elapsed_seconds=390,
            cycle_cost=4,
        ),
        _state(
            3,
            phase="enumerate",
            label="Firmware finds memory outside the slots",
            description=L(
                novice=(
                    "Now the firmware looks at the plug-in cards at the back "
                    "of the server, the same kind of slots that normally "
                    "hold network cards. Four of them hold something "
                    "unusual: cards that carry memory. Each one has four "
                    "more memory sticks on it and speaks a language called "
                    "CXL, which lets a processor use memory on a card as if "
                    "it were its own. The firmware sets them up, and the "
                    "memory counter climbs from 6,144 to 8,192 gigabytes. "
                    "No slot beside a processor was added. The extra 2,048 "
                    "gigabytes are simply somewhere else."
                ),
                plain=(
                    "Firmware walks the PCIe slots and finds four CXL memory "
                    "expansion cards. CXL (Compute Express Link) runs over "
                    "PCIe wiring but lets the processor treat a device's "
                    "memory as ordinary memory. Each card carries four "
                    "128 GB DIMMs. Firmware trains them and adds them to the "
                    "memory map: memory online goes from 6,144 GB to "
                    "8,192 GB, past what the 24 slots can hold. The cards' "
                    "DIMMs run at 4,400 MT/s, slower than the 6,400 MT/s "
                    "they are rated for."
                ),
                standard=(
                    "Firmware enumerates the PCIe riser slots and finds four "
                    "Dell CXL Memory Expansion Add-In Cards. CXL (Compute "
                    "Express Link) uses PCIe electricals, and a Type 3 "
                    "device is the kind that only offers memory; Dell "
                    "supports only Type 3 on the R7725 although the "
                    "processors support all three types. Each card is a "
                    "full-height, half-length board with four 128 GB RDIMMs "
                    "behind a CXL controller. Memory online steps from "
                    "6,144 GB to 8,192 GB: past the DIMM ceiling, with no "
                    "new channel and no new slot on the board. The costs are "
                    "already visible. Dell runs the cards' DIMMs at "
                    "4,400 MT/s, and every access will cross a link. "
                    "Firmware can describe this memory to the OS merged "
                    "with the DIMMs or as a separate, special-purpose range; "
                    "the trace follows the separate description."
                ),
                technical=(
                    "CXL enumeration: 4x Type 3 AIC (2 per CPU, x8 + x8 "
                    "ports), 4x 128 GB RDIMM each at 4,400 MT/s running "
                    "speed (Dell). memoryOnlineGb 6,144 -> 8,192, above the "
                    "6 TB RDIMM maximum. Firmware describes the range "
                    "separately (EFI special-purpose memory, own proximity "
                    "domain) rather than merged into the DIMM nodes; the "
                    "trace assumes that mode."
                ),
                expert=(
                    "4x CXL Type 3 AIC enumerated, +2,048 GB: 8,192 GB "
                    "online on a 6 TB board. Special-purpose mode assumed."
                ),
            ),
            active_regions=_PLATFORM + _DIMMS + _CXL,
            power_watts=560,
            memory_online_gb=TOTAL_GB,
            numa_nodes=0,
            cpuless_nodes=0,
            resident_dimm_gb=0,
            resident_cxl_gb=0,
            hot_in_cxl_gb=0,
            migrated_gb=0,
            elapsed_seconds=450,
            cycle_cost=3,
        ),
        _state(
            4,
            phase="boot",
            label="The OS boots and sees three NUMA nodes, one with no processors",
            description=L(
                novice=(
                    "The operating system, Linux here, starts from a small "
                    "pair of boot drives. As it starts it sorts the "
                    "server's memory into neighbourhoods called NUMA nodes: "
                    "memory that is close to a given processor. Normally a "
                    "two-processor server has two. This one has three. The "
                    "third neighbourhood has 2,048 gigabytes of memory and "
                    "no processor living in it at all: that is the memory "
                    "on the cards. To every program on the machine it is "
                    "just more memory. Nobody has to rewrite anything to "
                    "use it."
                ),
                plain=(
                    "Linux boots from the BOSS boot device and reads the "
                    "firmware's memory description. It builds three NUMA "
                    "nodes (non-uniform memory access: groups of memory by "
                    "how near they are to a processor). Nodes 0 and 1 each "
                    "have a processor and 3,072 GB of DIMMs. Node 2 has "
                    "2,048 GB and no processors: the CXL cards. Programs "
                    "need no change to use it, because the kernel hands out "
                    "its pages like any others. The kernel also ranks it as "
                    "a slower tier."
                ),
                standard=(
                    "The OS boots from the BOSS device (Dell's mirrored M.2 "
                    "boot module) and builds its NUMA topology from the "
                    "firmware tables. Two nodes are the usual kind: a "
                    "processor with its twelve DIMMs, 3,072 GB each. The "
                    "third has memory and no processors, which is how CXL "
                    "memory appears to software: Linux brings the "
                    "special-purpose range online as ordinary system memory "
                    "on its own node. From here the idea is complete in "
                    "principle. Any process can be given pages on node 2 by "
                    "the kernel's normal allocator, so the application "
                    "changes counter has nothing to count. The kernel also "
                    "places the node in a lower memory tier, using the "
                    "performance data firmware reports, which is what later "
                    "lets it demote and promote pages. This sequence is "
                    "Linux's documented behaviour, not a Dell-published "
                    "procedure for this card."
                ),
                technical=(
                    "Boot from BOSS. NUMA: node 0 and node 1 (192 cores + "
                    "3,072 GB each), node 2 (0 CPUs, 2,048 GB) from the CXL "
                    "range, onlined as system RAM via the dax/kmem path. "
                    "Memory tiers from HMAT/CDAT put node 2 below the DRAM "
                    "tier. Demotion (/sys/kernel/mm/numa/demotion_enabled) "
                    "and tiering-mode NUMA balancing "
                    "(kernel.numa_balancing=2) enabled. numaNodes = 3, "
                    "cpulessNodes = 1."
                ),
                expert=(
                    "3 NUMA nodes, node 2 CPU-less (2,048 GB CXL), lower "
                    "tier. Demotion + tiering balancing on."
                ),
            ),
            active_regions=_PLATFORM + _DIMMS + _CXL + _NODES + ["boss", "ocp-nic"],
            power_watts=620,
            memory_online_gb=TOTAL_GB,
            numa_nodes=3,
            cpuless_nodes=1,
            resident_dimm_gb=0,
            resident_cxl_gb=0,
            hot_in_cxl_gb=0,
            migrated_gb=0,
            elapsed_seconds=540,
            cycle_cost=3,
        ),
        _state(
            5,
            phase="fill",
            label="A workload fills the DIMMs",
            description=L(
                novice=(
                    "A database starts and begins loading its data from the "
                    "fast storage drives into memory, so that it can answer "
                    "questions without touching a drive again. Altogether "
                    "it wants 7,200 gigabytes, which is more than the 24 "
                    "sticks hold. The operating system gives it the nearest "
                    "memory first, the sticks beside each processor, "
                    "because that memory is the fastest. Six thousand "
                    "gigabytes later those are full. The memory on the "
                    "cards has not been used yet."
                ),
                plain=(
                    "An in-memory database (illustrative: 7,200 GB) starts "
                    "loading from the NVMe drives. Linux allocates each new "
                    "page on the node of the processor that touched it, so "
                    "the DIMMs on nodes 0 and 1 fill first. At 6,000 GB "
                    "they are full; the remaining 144 GB belongs to the "
                    "operating system (illustrative). Node 2, the CXL "
                    "memory, still holds nothing. Every access so far is "
                    "DIMM-fast."
                ),
                standard=(
                    "A workload starts: an illustrative in-memory database "
                    "of 7,200 GB, loaded from the E3.S NVMe drives. Under "
                    "Linux's default policy a page is allocated on the node "
                    "of the processor that first touches it, so nodes 0 and "
                    "1 fill and node 2 stays empty. After 6,000 GB the DIMMs "
                    "are full (144 GB is held back for the OS, "
                    "illustrative). Nothing has crossed the CXL link, and "
                    "mean access latency is the DRAM figure, about 100 ns "
                    "(the figure Meta's TPP paper uses). On a server "
                    "without the cards, the next gigabyte would go to swap "
                    "or the load would fail."
                ),
                technical=(
                    "Workload load from NVMe, first-touch local allocation: "
                    "6,000 GB resident on nodes 0 and 1, node 2 empty. "
                    "cxlAccessPercent 0, meanAccessNs = 100 (DRAM, per "
                    "TPP). DIMM nodes now at their watermarks."
                ),
                expert="6,000 GB on DIMM nodes, node 2 empty, 100 ns.",
            ),
            active_regions=_PLATFORM + _DIMMS + ["numa-node-0", "numa-node-1", "e3s-nvme", "ocp-nic"],
            power_watts=1750,
            memory_online_gb=TOTAL_GB,
            numa_nodes=3,
            cpuless_nodes=1,
            resident_dimm_gb=DIMM_USABLE_GB,
            resident_cxl_gb=0,
            hot_in_cxl_gb=0,
            migrated_gb=0,
            elapsed_seconds=1740,
            cycle_cost=4,
        ),
        _state(
            6,
            phase="spill",
            label="The DIMMs are full — new pages land in CXL memory",
            description=L(
                novice=(
                    "The database keeps loading, and the last 1,200 "
                    "gigabytes have nowhere to go beside the processors. "
                    "So the operating system puts them in the memory on the "
                    "cards. The database does not know and does not care; "
                    "it asked for memory and got memory. Nothing was pushed "
                    "out to the drives. There is a catch, though. The data "
                    "landed on the cards because it arrived last, not "
                    "because it is rarely used. About a third of it is data "
                    "the database reads constantly, and every one of those "
                    "reads now takes the slower road. Average speed drops."
                ),
                plain=(
                    "The last 1,200 GB of the load find the DIMM nodes full, "
                    "so the kernel falls back to the next node with free "
                    "memory: node 2, the CXL cards. The whole 7,200 GB is "
                    "now in memory, on a server whose slots hold 6,144 GB. "
                    "Swapped to disk: zero. The cost shows in the latency. "
                    "Pages spilled in load order, so a third of what "
                    "spilled, 400 GB, is hot data. About 17% of accesses "
                    "now cross the CXL link at up to 300 ns (Dell's idle "
                    "figure), and the mean rises from 100 ns to about "
                    "133 ns."
                ),
                standard=(
                    "The remaining 1,200 GB of the load cannot be placed on "
                    "nodes 0 or 1, so the allocator falls back to node 2. "
                    "The application made the same calls as before; the "
                    "whole 7,200 GB is resident, 6,000 GB in DIMMs and "
                    "1,200 GB behind the CXL link, and nothing is swapped. "
                    "This is the fit the cards were bought for. It is not "
                    "yet a good placement. Pages spilled in arrival order, "
                    "which knows nothing about how often they are read, so "
                    "the spill is a third hot, like the workload: 400 GB of "
                    "the hot set is on the slow tier. With nine accesses in "
                    "ten going to the hot set, about 17% of all accesses "
                    "cross the link, and the mean access latency is about "
                    "133 ns against 100 ns (model: 100 ns DRAM, 300 ns CXL, "
                    "Dell's stated upper bound for idle latency)."
                ),
                technical=(
                    "Fallback allocation to node 2: 6,000 GB DIMM + 1,200 GB "
                    "CXL resident, swappedToDiskGb = 0 (computed). Spill is "
                    "heat-blind: hotInCxlGb = 1,200 x (2,400 / 7,200) = 400. "
                    "CXL access share = 0.9 x 400/2,400 + 0.1 x 800/4,800 = "
                    "16.7%; meanAccessNs = 133 (100 ns / 300 ns model)."
                ),
                expert=(
                    "Spill 1,200 GB to node 2, 400 GB of it hot. 16.7% of "
                    "accesses on CXL, 133 ns. No swap."
                ),
            ),
            active_regions=_PLATFORM + _DIMMS + _CXL + _NODES + ["e3s-nvme", "ocp-nic"],
            power_watts=1820,
            memory_online_gb=TOTAL_GB,
            numa_nodes=3,
            cpuless_nodes=1,
            resident_dimm_gb=DIMM_USABLE_GB,
            resident_cxl_gb=spill_cxl,
            hot_in_cxl_gb=hot_spilled,
            migrated_gb=0,
            elapsed_seconds=1980,
            cycle_cost=3,
        ),
        _state(
            7,
            phase="tier",
            label="The kernel sorts pages: cold ones out, hot ones back",
            description=L(
                novice=(
                    "Now the operating system tidies up, and this is the "
                    "slow part. It watches which pieces of data are read "
                    "often and which are hardly touched. Busy data that "
                    "ended up on the cards is moved back beside the "
                    "processors, and to make room, quiet data beside the "
                    "processors is moved out to the cards. Each move is a "
                    "copy followed by a quiet switch of address, so nothing "
                    "is lost and the database never notices. Eight hundred "
                    "gigabytes change places. The amount of data on the "
                    "cards is exactly what it was before, 1,200 gigabytes. "
                    "What changed is which data. It takes a long time "
                    "because the system has to watch before it can know, "
                    "and until it finishes the database runs at the slower "
                    "average."
                ),
                plain=(
                    "The kernel's memory tiering goes to work. It samples "
                    "page accesses to learn which pages are hot, promotes "
                    "hot pages from node 2 to the DIMM nodes, and demotes "
                    "cold pages the other way to make room. 400 GB go up "
                    "and 400 GB go down: 800 GB migrated in all. The split "
                    "stays 6,000 GB and 1,200 GB, but now none of the hot "
                    "set is in CXL memory. Only 2.5% of accesses cross the "
                    "link and the mean falls to about 105 ns. This is the "
                    "longest stage: learning page heat takes time and the "
                    "kernel limits how fast it migrates."
                ),
                standard=(
                    "Tiering is the honest cost of the idea, and the "
                    "longest stage. With demotion enabled, reclaim on a "
                    "full DIMM node migrates cold pages to the lower tier "
                    "before it would consider swap; with NUMA balancing in "
                    "its memory-tiering mode, the kernel samples accesses "
                    "by unmapping pages and catching the faults, and "
                    "promotes pages it finds hot on node 2. Here 400 GB of "
                    "hot pages come back and 400 GB of cold pages go out: "
                    "800 GB migrated, each page copied and remapped, none "
                    "lost. The split in gigabytes is unchanged, 6,000 and "
                    "1,200. The hot set on CXL is now zero, the share of "
                    "accesses crossing the link falls from 16.7% to 2.5%, "
                    "and the mean returns to about 105 ns. Placement "
                    "decided the speed; it never decided whether the "
                    "workload fit. The Pro Max GB300 twin makes the same "
                    "trade between HBM and LPDDR5X. It is slow because the "
                    "kernel must observe before it can sort, and promotion "
                    "is rate-limited so that sorting does not itself "
                    "become the workload."
                ),
                technical=(
                    "Demotion on reclaim (demotion_enabled) plus "
                    "NUMA_BALANCING_MEMORY_TIERING hint-fault promotion, "
                    "bounded by numa_balancing_promote_rate_limit_MBps. "
                    "400 GB promoted, 400 GB demoted: migratedGb = 800. "
                    "Resident split unchanged (6,000 / 1,200); hotInCxlGb "
                    "400 -> 0; CXL access share 16.7% -> 0.1 x 1,200/4,800 "
                    "= 2.5%; meanAccessNs 133 -> 105. Max dwell: heat "
                    "detection and rate-limited migration. Timings "
                    "illustrative."
                ),
                expert=(
                    "Tiering: 800 GB migrated, hot-in-CXL 400 -> 0, CXL "
                    "access 16.7% -> 2.5%, 133 -> 105 ns. Split unchanged."
                ),
            ),
            active_regions=_PLATFORM + _DIMMS + _CXL + _NODES,
            power_watts=1850,
            memory_online_gb=TOTAL_GB,
            numa_nodes=3,
            cpuless_nodes=1,
            resident_dimm_gb=DIMM_USABLE_GB,
            resident_cxl_gb=spill_cxl,
            hot_in_cxl_gb=0,
            migrated_gb=2 * hot_spilled,
            elapsed_seconds=4380,
            cycle_cost=6,
        ),
        _state(
            8,
            phase="steady",
            label="Steady — hot pages in DIMMs, cold pages in CXL, nothing on disk",
            description=L(
                novice=(
                    "Hours later the server has settled. The database's "
                    "busy data lives in the memory beside the processors, "
                    "its quiet data lives on the cards, and none of it was "
                    "ever pushed out to the drives. The database is the "
                    "same program it was on any other server: the count of "
                    "changes made to it is zero. It runs a little slower "
                    "than it would if all 7,200 gigabytes could sit beside "
                    "the processors, about five percent in this example, "
                    "but that was never possible. The sockets ran out at "
                    "6,144."
                ),
                plain=(
                    "Steady state. 7,200 GB resident on a server with 6 TB "
                    "of DIMM slots: 6,000 GB in DIMMs including the whole "
                    "hot set, 1,200 GB of cold data in CXL memory, zero "
                    "swapped, zero application changes. Mean access latency "
                    "is about 105 ns, against 100 ns for DIMMs alone and "
                    "300 ns if everything sat behind the link. The kernel "
                    "keeps sorting in the background as the hot set "
                    "drifts."
                ),
                standard=(
                    "Steady. The workload is 1,056 GB larger than every "
                    "DIMM slot in the chassis can hold, and it is all in "
                    "memory: the hot set and most of the cold set in the "
                    "DIMMs, 1,200 GB of cold pages behind the CXL link. "
                    "Application changes: zero on every step. Swapped to "
                    "disk: zero on every step. The price is what the "
                    "latency row shows, about 105 ns against 100 ns, plus "
                    "the hour the kernel spent getting there and the "
                    "background work of keeping it so as the hot set "
                    "moves. The figures are a model. The 300 ns is Dell's "
                    "upper bound for idle latency, the cards' link also has "
                    "far less bandwidth than 24 DDR5 channels, and a "
                    "workload whose hot set does not fit in the DIMMs would "
                    "pay much more."
                ),
                technical=(
                    "Steady: 6,000 GB DIMM (all 2,400 GB hot + 3,600 GB "
                    "cold), 1,200 GB CXL (cold). applicationChanges = 0, "
                    "swappedToDiskGb = 0, migratedGb fixed at 800. "
                    "cxlAccessPercent 2.5, meanAccessNs 105 vs 100 "
                    "all-DIMM and 300 all-CXL. Bandwidth ceilings: 24 "
                    "DDR5-6400 channels ~1,229 GB/s vs 4 x8 Gen5 links "
                    "~128 GB/s (link arithmetic; Gen5 assumed)."
                ),
                expert=(
                    "Steady: 7,200 GB resident on a 6 TB board, hot set all "
                    "DRAM, 2.5% CXL access, 105 ns. 0 changes, 0 swap."
                ),
            ),
            active_regions=_PLATFORM + _DIMMS + _CXL + _NODES + ["ocp-nic"],
            power_watts=1700,
            memory_online_gb=TOTAL_GB,
            numa_nodes=3,
            cpuless_nodes=1,
            resident_dimm_gb=DIMM_USABLE_GB,
            resident_cxl_gb=spill_cxl,
            hot_in_cxl_gb=0,
            migrated_gb=2 * hot_spilled,
            elapsed_seconds=15180,
            cycle_cost=2,
        ),
    ]
