"""Pure placement engine for the PowerEdge R960.

``simulate()`` returns the deterministic trace of one four-socket server
bringing up 16 TB of memory, loading a 12 TB in-memory database, answering the
same queries under two memory placements, and losing a socket. Same purity
rule as every other twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock; each ``PlacementState`` is
plain data. ``cycle_cost`` marks the long stage (training 64 DIMMs) so the UI
dwells on it. The trace carries no clock field on purpose: Dell publishes no
duration for memory training or for anything else here, and the twin states
none.

Every counter in a state is computed from a small per-step plan: which sockets
are online, whether their memory is trained, where the database's pages are
and whether queries are running. Nothing is typed in twice.

What is sourced and what is not (README.md has the full split).

Sourced: four sockets, up to 60 cores each, 64 DDR5 slots, 16 TB (Dell's
product page); eight memory channels per processor, 4800 MT/s with one DIMM
per channel and 4400 MT/s with two, up to four UPI links (Intel's
specification page for the 60-core Xeon Platinum 8490H).

Derived: 16 DIMMs per socket, two per channel, 256 GB per DIMM, 4 TB per
socket, and the bus rate ``channels x MT/s x 8 bytes``.

Illustrative: the remote-to-local latency ratio (1.7), the capacity of the
path between two sockets (40 GB/s each way), the shared-data fraction (10%),
the database (12 TB, one thread per core), and the order of events.

The model
---------

``n`` sockets are online and threads are spread evenly over them. A thread's
access is local with probability ``p`` and otherwise goes to one of the other
``n - 1`` sockets, each equally often.

* Interleaved: pages are striped over every socket, so ``p = 1 / n``.
* NUMA-aware: a thread's own data is on its own socket and only the shared
  fraction ``s`` is elsewhere, so ``p = 1 - s``. Counting every shared access
  as remote is the worst case for this policy.

Latency, as a multiple of a local access: ``p + (1 - p) * r``.

Bandwidth. Let ``X`` be the memory traffic one socket's threads sustain.
The channels of socket ``j`` serve ``j``'s own local traffic ``X * p`` plus
remote traffic ``X * (1 - p) / (n - 1)`` from each of the other ``n - 1``
sockets, which sums to ``X``; so ``X <= B``, the channel bus rate. The path
from socket ``j`` to socket ``i`` carries ``X * (1 - p) / (n - 1)``; so
``X <= C * (n - 1) / (1 - p)`` for a path capacity ``C``. ``X`` is the smaller
of the two, and the limiter is whichever bound it is.

What the model leaves out: the real UPI wiring (it assumes one path of equal
capacity between every pair of sockets, and Dell's topology was not read),
cache-coherency traffic on the links, the gap between a bus rate and measured
bandwidth, latency rising with load, and sub-NUMA clustering.
"""

from __future__ import annotations

from fractions import Fraction
from typing import NamedTuple

from twinkit import numa

from .leveling import L
from .models import Arithmetic, PlacementState

# --- Sourced ---------------------------------------------------------------

SOCKETS = 4                  # Dell: up to four processors
CORES_PER_SOCKET = 60        # Dell: up to 60 cores per processor
DIMM_SLOTS = 64              # Dell: 64 DDR5 DIMM slots
MEMORY_TOTAL_GB = 16 * 1024  # Dell: maximum RAM 16 TB
CHANNELS_PER_SOCKET = 8      # Intel: max memory channels, Xeon Platinum 8490H
SPEED_1DPC_MTS = 4800        # Intel and Dell: one DIMM per channel
SPEED_2DPC_MTS = 4400        # Intel: two DIMMs per channel
UPI_LINKS_MAX = 4            # Intel: max UPI links per processor

# --- Derived ---------------------------------------------------------------

BYTES_PER_TRANSFER = 8       # a DDR5 channel moves 64 data bits per transfer


def dimms_per_socket(slots: int = DIMM_SLOTS, sockets: int = SOCKETS) -> int:
    return slots // sockets


def dimms_per_channel(
    slots: int = DIMM_SLOTS,
    sockets: int = SOCKETS,
    channels: int = CHANNELS_PER_SOCKET,
) -> int:
    return slots // (sockets * channels)


DIMM_GB = MEMORY_TOTAL_GB // DIMM_SLOTS            # 256
MEMORY_PER_SOCKET_GB = MEMORY_TOTAL_GB // SOCKETS  # 4,096


def peak_bandwidth_mbs(channels: int, mts: int) -> int:
    """The bus rate of one socket's memory channels, in MB/s: every channel
    moves ``mts`` million transfers a second of eight bytes each. An upper
    bound on what the channels can carry, not a measured figure."""
    return channels * mts * BYTES_PER_TRANSFER


#: The full build has two DIMMs on every channel, so it runs at 4400 MT/s.
CHANNEL_PEAK_MBS = peak_bandwidth_mbs(CHANNELS_PER_SOCKET, SPEED_2DPC_MTS)  # 281,600

# --- Illustrative ----------------------------------------------------------

REMOTE_RATIO_MILLI = 1700    # a remote access costs 1.7 local accesses
LINK_CAPACITY_MBS = 40_000   # one socket-to-socket path, each way
SHARED_PER_10K = 1000        # 10% of a thread's accesses touch shared data
DATABASE_GB = 12 * 1024      # a 12 TB in-memory database
OFFLINE_SOCKET = 4           # the socket taken out in the service step

# --- Map regions -----------------------------------------------------------

FANS = [f"fan-{i}" for i in range(1, 7)]
CPUS = [f"cpu-{i}" for i in range(1, SOCKETS + 1)]
PSUS = [f"psu-{i}" for i in range(1, 5)]
PCIE = [f"pcie-{i:02d}" for i in range(1, 13)]
LINKS = "socket-links"


def bank_ids(socket: int) -> list[str]:
    return [f"dimm-{socket}a", f"dimm-{socket}b"]


BANKS = [b for s in range(1, SOCKETS + 1) for b in bank_ids(s)]
STANDBY = [*PSUS, "idrac"]
PERIPHERALS = ["drive-bay", "boss", *PCIE, "ocp-lom"]


# --- The pure NUMA functions ----------------------------------------------
# The arithmetic is ``twinkit.numa`` (DCI-220), shared with the R9810 and the
# R7725. These wrappers keep this twin's units (per 10,000, thousandths,
# MB/s) and its choice that every shared access is remote.


def local_per_10k(policy: str, sockets: int, shared_per_10k: int = SHARED_PER_10K) -> int:
    """Of 10,000 accesses a thread makes, how many land on its own socket."""
    if sockets < 1 or policy == "none":
        return 0
    if policy == "interleaved":
        shares = numa.interleaved_shares(sockets)
    elif policy == "numa-aware":
        shares = numa.first_touch_shares(
            sockets, Fraction(shared_per_10k, 10_000), shared_rule=numa.ALL_REMOTE
        )
    elif sockets == 1:
        return 10_000
    else:
        raise ValueError(f"unknown policy {policy!r}")
    return int(shares[numa.NEAR] * 10_000)


def latency_milli(local: int, ratio_milli: int = REMOTE_RATIO_MILLI) -> int:
    """Average access latency in thousandths of a local access:
    ``p * 1 + (1 - p) * r``, with ``p = local / 10,000``."""
    p = Fraction(local, 10_000)
    return int(
        numa.mean_cost(
            {numa.NEAR: p, numa.FAR: 1 - p},
            {numa.NEAR: numa.Tier("near", 1000), numa.FAR: numa.Tier("far-socket", ratio_milli)},
        )
    )


def bandwidth_mbs(
    local: int,
    sockets: int,
    channel_peak_mbs: int = CHANNEL_PEAK_MBS,
    link_capacity_mbs: int = LINK_CAPACITY_MBS,
) -> tuple[int, str]:
    """Memory traffic one socket's threads can sustain, and what stops it:
    ``min(B, C * (n - 1) / (1 - p))``."""
    mbs, limiter = numa.bandwidth(
        channel_peak_mbs, link_capacity_mbs, sockets - 1, Fraction(10_000 - local, 10_000)
    )
    return int(mbs), limiter


def link_util_permille(
    local: int,
    sockets: int,
    traffic_mbs: int,
    link_capacity_mbs: int = LINK_CAPACITY_MBS,
) -> int:
    """How full one socket-to-socket path is, per thousand, when a socket's
    threads move ``traffic_mbs``: ``B * (1 - p) / ((n - 1) * C)``."""
    used = numa.path_utilisation(
        traffic_mbs, Fraction(10_000 - local, 10_000), sockets - 1, link_capacity_mbs
    )
    return round(used * 1000)


def link_ceiling_mbs(
    local: int, sockets: int, link_capacity_mbs: int = LINK_CAPACITY_MBS
) -> int:
    """The traffic per socket at which the paths are full; 0 if nothing
    crosses one."""
    ceiling = numa.link_ceiling(
        link_capacity_mbs, sockets - 1, Fraction(10_000 - local, 10_000)
    )
    return 0 if ceiling is None else int(ceiling)


def arithmetic() -> Arithmetic:
    """The sums the trace rests on, as data for the UI and the tests."""
    inter = local_per_10k("interleaved", SOCKETS)
    aware = local_per_10k("numa-aware", SOCKETS)
    return Arithmetic(
        sockets=SOCKETS,
        cores_per_socket=CORES_PER_SOCKET,
        dimm_slots=DIMM_SLOTS,
        dimms_per_socket=dimms_per_socket(),
        channels_per_socket=CHANNELS_PER_SOCKET,
        dimms_per_channel=dimms_per_channel(),
        dimm_gb=DIMM_GB,
        memory_total_gb=MEMORY_TOTAL_GB,
        memory_per_socket_gb=MEMORY_PER_SOCKET_GB,
        speed_one_per_channel_mts=SPEED_1DPC_MTS,
        speed_two_per_channel_mts=SPEED_2DPC_MTS,
        peak_gbs_per_socket=CHANNEL_PEAK_MBS / 1000,
        peak_gbs_system=SOCKETS * CHANNEL_PEAK_MBS / 1000,
        peak_gbs_per_socket_one_per_channel=(
            peak_bandwidth_mbs(CHANNELS_PER_SOCKET, SPEED_1DPC_MTS) / 1000
        ),
        upi_links_per_processor_max=UPI_LINKS_MAX,
        remote_latency_ratio=REMOTE_RATIO_MILLI / 1000,
        link_capacity_gbs=LINK_CAPACITY_MBS / 1000,
        shared_percent=SHARED_PER_10K // 100,
        database_gb=DATABASE_GB,
        interleaved_local_percent=inter / 100,
        interleaved_latency_multiple=latency_milli(inter) / 1000,
        interleaved_bandwidth_gbs=bandwidth_mbs(inter, SOCKETS)[0] / 1000,
        aware_local_percent=aware / 100,
        aware_latency_multiple=latency_milli(aware) / 1000,
        aware_bandwidth_gbs=bandwidth_mbs(aware, SOCKETS)[0] / 1000,
    )


# --- The per-step plan and the counters computed from it -------------------


class Plan(NamedTuple):
    """Where things are at one step. Everything else is derived."""

    online: tuple[bool, ...]   # which sockets are out of reset
    trained: bool              # whether the online sockets' DIMMs are trained
    policy: str                # "none" | "interleaved" | "numa-aware"
    node_gb: tuple[int, ...]   # database GB resident on each socket's memory
    querying: bool


def memory_online_gb(plan: Plan) -> int:
    """Memory the operating system can reach: a DIMM is wired to one
    processor's memory controller, so it counts only while that processor is
    online and has trained it."""
    return MEMORY_PER_SOCKET_GB * sum(plan.online) if plan.trained else 0


def lit(plan: Plan, booted: bool) -> list[str]:
    """The regions with something happening, from the plan."""
    regions = [*STANDBY]
    if any(plan.online):
        regions += [*FANS, LINKS]
    for i, up in enumerate(plan.online, start=1):
        if up:
            regions.append(f"cpu-{i}")
            if plan.trained:
                regions += bank_ids(i)
    if booted:
        regions += PERIPHERALS
    return regions


def _state(plan: Plan, *, booted: bool = True, **fields) -> PlacementState:
    n = sum(plan.online)
    online = memory_online_gb(plan)
    used = sum(plan.node_gb)
    if plan.querying:
        local = local_per_10k(plan.policy, n)
        mbs, limiter = bandwidth_mbs(local, n)
        accesses, latency = 10_000, latency_milli(local)
        link_util = link_util_permille(local, n, mbs)
        ceiling = link_ceiling_mbs(local, n)
    else:
        local, mbs, limiter, accesses, latency = 0, 0, "none", 0, 0
        link_util, ceiling = 0, 0
    return PlacementState(
        active_regions=lit(plan, booted),
        policy=plan.policy,
        querying=plan.querying,
        sockets_online=n,
        cores_online=n * CORES_PER_SOCKET,
        dimms_trained=n * dimms_per_socket() if plan.trained else 0,
        memory_installed_gb=MEMORY_TOTAL_GB,
        memory_online_gb=online,
        memory_used_gb=used,
        memory_free_gb=online - used,
        memory_not_online_gb=MEMORY_TOTAL_GB - online,
        node_used_gb=list(plan.node_gb),
        database_gb=DATABASE_GB,
        accesses_per_10k=accesses,
        local_per_10k=local,
        remote_per_10k=accesses - local,
        latency_multiple=latency / 1000,
        bandwidth_per_socket_gbs=mbs / 1000,
        bandwidth_limiter=limiter,
        link_util_permille=link_util,
        link_ceiling_gbs=round(ceiling / 1000, 1),
        **fields,
    )


_NONE = (False,) * SOCKETS
_ALL = (True,) * SOCKETS
_THREE = tuple(i != OFFLINE_SOCKET for i in range(1, SOCKETS + 1))
_EMPTY = (0,) * SOCKETS
_EVEN = (DATABASE_GB // SOCKETS,) * SOCKETS
_EVEN_THREE = tuple(g if up else 0 for g, up in zip(_EVEN, _THREE))


def plans() -> list[Plan]:
    """The trace, step by step. Tests read this to recheck the counters."""
    return [
        Plan(_NONE, False, "none", _EMPTY, False),               # standby
        Plan(_ALL, False, "none", _EMPTY, False),                # post
        Plan(_ALL, True, "none", _EMPTY, False),                 # train
        Plan(_ALL, True, "none", _EMPTY, False),                 # boot
        Plan(_ALL, True, "interleaved", _EVEN, False),           # load
        Plan(_ALL, True, "interleaved", _EVEN, True),            # interleaved
        Plan(_ALL, True, "numa-aware", _EVEN, False),            # reload
        Plan(_ALL, True, "numa-aware", _EVEN, True),             # numa-aware
        Plan(_THREE, True, "numa-aware", _EVEN_THREE, True),     # service
        Plan(_ALL, True, "numa-aware", _EVEN, True),             # restored
    ]


def simulate() -> list[PlacementState]:
    """One server, one database, two placements, one socket lost: pure data."""
    p = plans()
    return [
        _state(
            p[0],
            booted=False,
            step=0,
            phase="standby",
            label="AC applied; the management controller wakes",
            description=L(
                novice=(
                    "The server is in the rack and its power cords are in. "
                    "It has not started. Only the power supplies at the back "
                    "and one small part are awake: the management controller, "
                    "which Dell calls iDRAC. It is a tiny separate computer "
                    "with its own network socket, and someone in another "
                    "building can use it to check the server and press its "
                    "power button. Look at the counters. The server has 16 "
                    "terabytes of memory fitted, an enormous amount, about a "
                    "thousand times a good laptop. None of it is usable yet, "
                    "because memory can do nothing until a processor has "
                    "switched it on and tested it."
                ),
                standard=(
                    "AC is applied and the supplies' standby output brings up "
                    "iDRAC9, the management controller. The four processors, "
                    "the 64 DIMMs and the fans are dark. The memory ledger "
                    "starts here: 16 TB installed, none of it online. "
                    "Installed memory is what the build sheet says; online "
                    "memory is what a processor has trained and the operating "
                    "system can reach, and the two are different numbers "
                    "three times in this trace. The chassis has four power "
                    "supply bays. Dell's manual lists the supplies; the twin "
                    "states no wattage for this build, because Dell publishes "
                    "no processor or memory power figures on the pages read."
                ),
                expert=(
                    "AC on, standby rail: iDRAC9 up, host dark. 16 TB "
                    "installed, 0 online. No wattage stated."
                ),
            ),
        ),
        _state(
            p[1],
            booted=False,
            step=1,
            phase="post",
            label="Four processors out of reset: 240 cores",
            description=L(
                novice=(
                    "The power button is pressed and the four processors "
                    "wake. A processor is the part that does the computing, "
                    "and most servers have one or two. This one has four, "
                    "each with 60 cores, so the counter jumps to 240 cores. "
                    "Two processors sit on the main board at the bottom of "
                    "the chassis. The other two sit on a second board above "
                    "it. The four are wired to each other so they can work "
                    "as one computer; the box in the middle of the map "
                    "stands for that wiring. The memory is still dark. Each "
                    "processor has its own 16 memory modules and has not "
                    "tested them yet."
                ),
                standard=(
                    "The host powers on and four 4th Generation Xeon "
                    "Scalable processors come out of reset: 60 cores each in "
                    "Dell's largest configuration, 240 in the box. "
                    "Processors 1 and 2 are on the system board and 3 and 4 "
                    "on the processor expansion module above it, which is "
                    "how four sockets and 64 DIMM slots fit a 4U chassis. "
                    "The sockets reach each other over Intel's Ultra Path "
                    "Interconnect. Intel lists up to four UPI links on the "
                    "60-core part; which socket each link goes to in the "
                    "R960 was not on the pages read, so the map draws the "
                    "links as one block marked topology to confirm. No "
                    "memory is online: every DIMM belongs to one processor's "
                    "memory controller, and none has been trained."
                ),
                expert=(
                    "4 x Xeon SP 4th gen out of reset, 240 cores. CPUs 1-2 "
                    "on the system board, 3-4 on the PEM. UPI up; topology "
                    "to confirm. 0 DIMMs trained."
                ),
            ),
        ),
        _state(
            p[2],
            booted=False,
            step=2,
            phase="train",
            label="Memory training: 64 DIMMs, sixteen per processor",
            description=L(
                novice=(
                    "Now each processor tests its memory. This is called "
                    "memory training. Signals to a memory module travel so "
                    "fast that the processor has to tune the timing for "
                    "every module, one wire group at a time, before it can "
                    "trust what it reads back. There are 64 modules here, 16 "
                    "for each processor, and each holds 256 gigabytes. The "
                    "more memory a server has, the longer this takes, and on "
                    "a machine this size it is the longest wait of the whole "
                    "start-up. The twin does not say how long, because Dell "
                    "does not publish a figure. When it finishes, the "
                    "counter reads 16 terabytes online, 4 for each "
                    "processor."
                ),
                standard=(
                    "Each processor trains its own memory: 16 DIMMs on 8 "
                    "DDR5 channels, two per channel, 64 in all. Training "
                    "tunes signal timing per DIMM and per byte lane, and its "
                    "duration grows with capacity, so on a 16 TB build it is "
                    "the longest stage of the trace. The twin gives it the "
                    "longest dwell and no number: Dell publishes no training "
                    "time. Two per channel has a price that is published. "
                    "Intel rates the 60-core part at 4800 MT/s with one DIMM "
                    "per channel and 4400 MT/s with two, so the full 64-DIMM "
                    "build runs at 4400. That makes the channel bus rate 8 x "
                    "4400 x 8 bytes = 281.6 GB/s per socket, where 32 DIMMs "
                    "at 4800 would give 307.2. Memory online goes from 0 to "
                    "16 TB: 64 x 256 GB, 4 TB behind each processor."
                ),
                expert=(
                    "64 RDIMMs trained, 16 per socket, 8 channels at 2DPC. "
                    "2DPC runs 4400 MT/s (Intel): 281.6 GB/s per socket bus "
                    "rate, 307.2 at 1DPC. 16 TB online, 4 TB per node. "
                    "Longest stage; no duration published."
                ),
            ),
            cycle_cost=8,
        ),
        _state(
            p[3],
            step=3,
            phase="boot",
            label="One memory image, four NUMA nodes",
            description=L(
                novice=(
                    "The operating system starts, and it sees one computer "
                    "with 240 cores and 16 terabytes of memory. A program "
                    "can ask for any of that memory and get it. That single "
                    "pool is the reason to buy a four-processor server. But "
                    "the pool is not the same all over. Each processor has "
                    "4 terabytes plugged in right beside it, and it reaches "
                    "that memory quickly. To reach the other 12 terabytes it "
                    "has to ask another processor to fetch it, which takes "
                    "longer. Engineers call each processor with its own "
                    "memory a NUMA node, and this server has four. For any "
                    "one core, three quarters of the memory is somebody "
                    "else's."
                ),
                standard=(
                    "The operating system boots and sees one address space: "
                    "240 cores and 16 TB. It also sees four NUMA nodes "
                    "(non-uniform memory access): each processor with the "
                    "4 TB wired to its own memory controller. A core reaches "
                    "its node's memory over its own channels and the other "
                    "12 TB through another processor, across a UPI link. So "
                    "for any core, a quarter of the memory is local and "
                    "three quarters is remote. That is the opposite end of "
                    "the R9810 twin, where one socket means nothing to "
                    "cross. Drives, the boot module and the PCIe slots are "
                    "up. Nothing is loaded: 16 TB online, 16 TB free."
                ),
                expert=(
                    "OS up: one address space, 240 cores, 16 TB, four NUMA "
                    "nodes of 4 TB. Per core, 1/4 local, 3/4 behind UPI. "
                    "0 used."
                ),
            ),
        ),
        _state(
            p[4],
            step=4,
            phase="load",
            label="The database loads 12 TB, striped over all four sockets",
            description=L(
                novice=(
                    "A database is started and reads 12 terabytes of data "
                    "from the drives into memory. An in-memory database "
                    "keeps everything in memory because memory is far faster "
                    "than any drive. This one is too big for most servers, "
                    "which is why it is here. For this first run the "
                    "database is told to spread its data evenly, a page at a "
                    "time, over all four processors' memory. That setting is "
                    "called interleaving. It is simple and it fills every "
                    "processor's memory equally: 3 terabytes on each, with "
                    "1 terabyte left free on each. Nothing is being asked of "
                    "the database yet."
                ),
                standard=(
                    "A 12 TB in-memory database loads from the NVMe bay. "
                    "For this run its memory policy is interleave: pages are "
                    "allocated round-robin over all four nodes, so each node "
                    "ends with 3 TB of the database and 1 TB free. "
                    "Interleaving is a common default for a large database "
                    "on a multi-socket host because it fills every node "
                    "evenly and no node runs out first. Placement is decided "
                    "here, at allocation, and a page stays where it was put. "
                    "The memory ledger reads 12 TB used, 4 TB free, 0 not "
                    "online. The database, its size and the one thread per "
                    "core it will run are the twin's example."
                ),
                expert=(
                    "12 TB loaded, policy interleave: 3 TB per node, 1 TB "
                    "free per node. Placement fixed at allocation. Workload "
                    "illustrative."
                ),
            ),
            cycle_cost=4,
        ),
        _state(
            p[5],
            step=5,
            phase="interleaved",
            label="Interleaved: one access in four is local",
            description=L(
                novice=(
                    "Queries start. All 240 cores are busy, each one reading "
                    "data from memory. Because the data was spread evenly "
                    "over four processors, a core finds what it wants in its "
                    "own processor's memory only one time in four. The other "
                    "three times it has to reach across to another "
                    "processor. Reaching across is slower. In this twin a "
                    "far read costs 1.7 times a near one, which is an "
                    "example figure, not Dell's. Averaged out, every read "
                    "costs about one and a half near reads: 1.525. The wires "
                    "between processors also fill up before the memory "
                    "does, so each processor moves 160 gigabytes a second "
                    "where its own memory could supply 281.6. The server is "
                    "working. It is just working with most of its memory at "
                    "arm's length."
                ),
                standard=(
                    "The query phase runs with interleaved memory. A "
                    "thread's page is on its own node with probability 1/4, "
                    "so of every 10,000 accesses 2,500 are local and 7,500 "
                    "cross a socket link. With a remote access costing 1.7 "
                    "local ones (illustrative; no Dell or Intel figure was "
                    "found), the average is 0.25 + 0.75 x 1.7 = 1.525 times "
                    "local. Bandwidth has two bounds. The channels allow "
                    "281.6 GB/s per socket. The links allow 40 GB/s each "
                    "way between a pair of sockets (illustrative), and with "
                    "three quarters of the traffic remote and split over "
                    "three peers that caps a socket's threads at 40 x 3 / "
                    "0.75 = 160 GB/s. The links bind first, so the limiter "
                    "reads interconnect. Nothing is broken: this is what one "
                    "memory image costs when nothing is placed."
                ),
                expert=(
                    "Interleaved, n = 4: p_local 0.25. Latency 0.25 + 0.75 "
                    "x 1.7 = 1.525 x local. Bandwidth min(281.6, 40 x 3 / "
                    "0.75) = 160 GB/s per socket, interconnect-bound. Ratio "
                    "and link capacity illustrative."
                ),
            ),
            cycle_cost=2,
        ),
        _state(
            p[6],
            step=6,
            phase="reload",
            label="Restarted NUMA-aware: each partition beside its threads",
            description=L(
                novice=(
                    "The database is stopped and started again with a "
                    "different setting. This time it splits its data into "
                    "four parts, one for each processor, and it pins each "
                    "group of cores to the part that sits in its own "
                    "processor's memory. This is called NUMA-aware "
                    "placement. It has to be done by loading again, because "
                    "data does not move by itself once it is in memory. The "
                    "counters look the same as after the first load: 12 "
                    "terabytes used, 3 on each processor. The same hardware "
                    "holds the same data. Only which data sits where has "
                    "changed, and no counter on this step can show that."
                ),
                standard=(
                    "The database restarts with NUMA-aware placement: four "
                    "partitions, each allocated on one node, with that "
                    "node's 60 threads bound to it. It is a restart and a "
                    "reload, because pages do not move when a policy "
                    "changes; they are placed when they are allocated. The "
                    "memory ledger is identical to the interleaved load: 12 "
                    "TB used, 3 TB per node, 4 TB free. That is the point of "
                    "the step. Nothing the build sheet or a capacity "
                    "dashboard shows differs between the two runs. Only the "
                    "mapping of threads to pages does."
                ),
                expert=(
                    "Restart, policy NUMA-aware: four partitions, one per "
                    "node, threads bound. Ledger identical to the "
                    "interleaved load: 12 TB used, 3 TB per node."
                ),
            ),
            cycle_cost=4,
        ),
        _state(
            p[7],
            step=7,
            phase="numa-aware",
            label="NUMA-aware: nine accesses in ten are local",
            description=L(
                novice=(
                    "The same queries run again on the same 240 cores. Now a "
                    "core finds its data in its own processor's memory nine "
                    "times in ten. The tenth time it needs something the "
                    "four parts share, such as a lookup table, and reaches "
                    "across. The average read now costs 1.07 near reads "
                    "where it cost 1.525 before. The wires between "
                    "processors are almost idle, so each processor can use "
                    "all that its own memory can supply, 281.6 gigabytes a "
                    "second where it managed 160. Compare this step with "
                    "the earlier query step. Same server, same memory, same "
                    "data, same work. The only thing that changed is where "
                    "the data was put."
                ),
                standard=(
                    "The same query phase, NUMA-aware. Only the shared "
                    "fraction of a thread's accesses leaves its node; the "
                    "twin sets that at 10% and counts all of it as remote, "
                    "which is the worst case for this policy. So 9,000 of "
                    "every 10,000 accesses are local, and the average is "
                    "0.9 + 0.1 x 1.7 = 1.07 times local against 1.525. The "
                    "link bound moves out of the way, 40 x 3 / 0.1 = 1,200 "
                    "GB/s, so the channels bind at 281.6 GB/s per socket "
                    "and the limiter reads channels. Sockets, cores, memory "
                    "used and the database are the same as in the "
                    "interleaved step, field for field. The two runs differ "
                    "only in placement, and a test holds them to that."
                ),
                expert=(
                    "NUMA-aware, s = 0.1: p_local 0.9. Latency 0.9 + 0.1 x "
                    "1.7 = 1.07 x local. Bandwidth min(281.6, 40 x 3 / 0.1) "
                    "= 281.6 GB/s per socket, channel-bound. All else equal "
                    "to the interleaved step."
                ),
            ),
            cycle_cost=2,
        ),
        _state(
            p[8],
            step=8,
            phase="service",
            label="Socket 4 offline: a quarter of the memory goes with it",
            description=L(
                novice=(
                    "Processor 4 is taken out of use for service. Look at "
                    "the memory counter. It has fallen from 16 terabytes to "
                    "12. Nobody touched a memory module. The 16 modules "
                    "beside processor 4 are still in their slots and still "
                    "healthy, but each module is wired to one processor and "
                    "to no other, so with that processor out nothing can "
                    "reach them. Exactly a quarter of the memory has gone "
                    "with a quarter of the processors. The part of the "
                    "database that lived there, 3 terabytes, cannot be "
                    "loaded, because the room that is left would be "
                    "completely full. The other three parts run as before. "
                    "The twin shows the sum here. It does not claim Dell "
                    "supports running on three processors."
                ),
                standard=(
                    "Socket 4 is offline for service. Its 16 DIMMs are "
                    "untouched and unreachable: a DIMM hangs off one "
                    "processor's memory controller and no other processor "
                    "has a path to it. Memory online falls from 16 TB to 12 "
                    "TB, exactly a quarter, and 60 cores go with it. The "
                    "database comes back with three partitions of 3 TB on "
                    "the three nodes left; the fourth would need every "
                    "remaining gigabyte and is not loaded, so 9 TB of 12 is "
                    "in memory. Queries on the three partitions are as "
                    "local as before: 90%, 1.07 times local. Whether Dell "
                    "supports a three-processor configuration was not on "
                    "the pages read. The step shows the arithmetic of "
                    "memory ownership, not a service procedure."
                ),
                expert=(
                    "Socket 4 offline: its 16 DIMMs unreachable. 12 TB "
                    "online, 4 TB not online, 180 cores. 9 of 12 TB of the "
                    "database loaded. p_local 0.9. Three-socket support "
                    "not confirmed with Dell."
                ),
            ),
            cycle_cost=2,
        ),
        _state(
            p[9],
            step=9,
            phase="restored",
            label="Four sockets again: 16 TB, placed with its threads",
            description=L(
                novice=(
                    "Processor 4 is back, its memory has been tested again, "
                    "and the last part of the database is loaded beside it. "
                    "The server is whole: 240 cores, 16 terabytes, all 12 "
                    "terabytes of the database in memory, and nine reads in "
                    "ten staying close to home. That is what four "
                    "processors buy: one pool of memory bigger than a "
                    "smaller server can hold. What they cost is that the "
                    "pool is in four places, and software has to be told to "
                    "keep each worker beside its own data. Left alone, most "
                    "of the memory is far away from whichever core asks."
                ),
                standard=(
                    "Socket 4 returns, its DIMMs retrain, and the fourth "
                    "partition loads onto its node. The end state is the "
                    "NUMA-aware query step again: 16 TB online, 12 TB used, "
                    "90% of accesses local, 1.07 times local latency, the "
                    "channels as the limiter. A four-socket server sells "
                    "one address space larger than a two-socket server can "
                    "hold. The price is that the address space is four "
                    "nodes, and the difference between using it well and "
                    "badly is 1.07 against 1.525 in latency and 281.6 "
                    "against 160 GB/s in bandwidth in this illustrative "
                    "model, with no change to the hardware. The R9810 twin "
                    "is the other end of the same idea: one socket, and "
                    "nothing to cross."
                ),
                expert=(
                    "Socket 4 back, retrained, partition 4 loaded. 16 TB "
                    "online, 12 TB used, p_local 0.9, 1.07 x, 281.6 GB/s "
                    "channel-bound. Versus interleaved: 1.525 x, 160 GB/s."
                ),
            ),
        ),
    ]
