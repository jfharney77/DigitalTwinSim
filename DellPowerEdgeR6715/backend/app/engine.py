"""Pure memory-population engine for the Dell PowerEdge R6715.

``simulate()`` returns the deterministic trace of one R6715 as its 24 DIMM
slots are filled. Same purity rule as every other twin in this repo: no
FastAPI, no IO, no timers, no randomness. The frontend owns the playback
clock, and each ``PopulateState`` is plain data the renderer consumes. The
trace is a sequence of builds, not a timeline, so it carries no clock.

The one idea is **the second DIMM on a channel**. The processor has twelve
DDR5 memory channels and the board puts two slots on each. One DIMM on every
channel runs the memory bus at 5,200 MT/s. A second DIMM on a channel
doubles what that channel holds and lowers the speed: to 4,400 MT/s with
single-rank 16 GB modules, to 4,000 MT/s with every larger module Dell
lists. Capacity goes up and the bandwidth ceiling goes down, and
``evaluate()`` is the only place either number is computed.

Sourced (Dell's R6715 Installation and Service Manual and dell.com product
page; see anatomy.py and README.md): one socket, 12 channels, 24 slots, the
channel-to-slot table, the supported memory matrix with its speeds at one
and two DIMMs per channel, the allowed DIMM counts and the order slots are
filled in, the 6 TB maximum, and which modules need high-performance fans.

The twin's reading, not Dell's statement (README.md says why):

* A 16 or 20 DIMM build is the first 16 or 20 slots of Dell's second list,
  which fills both slots of a channel before moving to the next, so it is
  eight or ten channels with two DIMMs each and the rest empty.
* The memory bus runs at one speed for the whole socket, so one doubled
  channel sets the speed for all twelve. Dell allows no build that mixes
  one and two DIMMs per channel and publishes no speed for one.
* Bandwidth is the arithmetic ceiling, channels x MT/s x 8 bytes. It is
  not a measurement, and real throughput is lower.
"""

from __future__ import annotations

from typing import NamedTuple, Sequence

from .leveling import L
from .models import (
    ContrastRow,
    KitRow,
    PopulateState,
    UpgradeOption,
    UpgradePlan,
    UpgradeStart,
)

# --- Published figures (Dell R6715 Installation and Service Manual) -------
SOCKETS = 1
CHANNELS = "ABCDEFGHIJKL"
CHANNEL_COUNT = len(CHANNELS)   # 12
SLOTS_PER_CHANNEL = 2
SLOTS_TOTAL = CHANNEL_COUNT * SLOTS_PER_CHANNEL  # 24

#: "Memory channels" tables: channel -> (first slot, second slot). Slot n is
#: Dell's A<n>. The second slot of a channel is always the first plus twelve.
CHANNEL_SLOTS: dict[str, tuple[int, int]] = {
    "A": (1, 13), "B": (5, 17), "C": (3, 15), "D": (9, 21),
    "E": (7, 19), "F": (11, 23), "G": (2, 14), "H": (6, 18),
    "I": (4, 16), "J": (10, 22), "K": (8, 20), "L": (12, 24),
}

#: "Memory population rules", first row: A1 to A12, and
#: "1, 2, 4, 6, 8, 10, 12 DIMMs are allowed."
ONE_DPC_ORDER: tuple[int, ...] = tuple(range(1, 13))
ONE_DPC_COUNTS = (1, 2, 4, 6, 8, 10, 12)
#: Second row: A1, A13, A2, A14 ... A12, A24, and "16, 20, 24 DIMMs are
#: allowed." (The page text read for this twin skips A9 and A21 in the
#: list; the pattern and the count of 24 put them where they are here.)
TWO_DPC_ORDER: tuple[int, ...] = tuple(
    slot for first in range(1, 13) for slot in (first, first + 12)
)
TWO_DPC_COUNTS = (16, 20, 24)

#: DIMMs are rated 6,400 MT/s and run at 5,200 with one on a channel.
RATED_MTS = 6400
ONE_DPC_MTS = 5200


class Rdimm(NamedTuple):
    gb: int
    rank: str
    two_dpc_mts: int
    #: Dell's thermal restriction matrix lists the HPR Silver fan for this
    #: module in every configuration (96, 128 and 256 GB).
    needs_hpr_fans: bool


#: "Supported memory matrix": every RDIMM Dell lists for the R6715.
RDIMMS: dict[int, Rdimm] = {
    16: Rdimm(16, "1R", 4400, False),
    32: Rdimm(32, "2R", 4000, False),
    64: Rdimm(64, "2R", 4000, False),
    96: Rdimm(96, "2R", 4000, True),
    128: Rdimm(128, "2R", 4000, True),
    256: Rdimm(256, "8R", 4000, True),
}
LARGEST_GB = max(RDIMMS)
MAX_CAPACITY_GB = SLOTS_TOTAL * LARGEST_GB   # 6,144 GB: Dell's "6 TB max"

#: A DDR5 channel moves 64 bits of data, 8 bytes, on every transfer.
BYTES_PER_TRANSFER = 8

# --- The trace's build (illustrative choice of a sourced module) ----------
TRACE_DIMM_GB = 64
DENSER_DIMM_GB = 128
#: The counts the trace visits. Thirteen is the one Dell does not allow.
ODD_COUNT = 13

# --- The two siblings in the contrast panel -------------------------------
#: From the R7725 twin (Dell's R7725 technical guide, Rev. A05): two
#: sockets, twelve channels each, one slot per channel, up to 6,400 MT/s.
R7725_SOCKETS = 2
R7725_CHANNELS = 24
R7725_MTS = 6400
#: From the R9810 twin (Dell's May 2026 press release; Techzine reporting
#: Intel): one socket, sixteen channels, up to 12,800 MT/s. No capacity.
R9810_SOCKETS = 1
R9810_CHANNELS = 16
R9810_MTS = 12_800


class Population(NamedTuple):
    """What one set of filled slots amounts to."""

    dimm_gb: int
    slots: tuple[int, ...]
    channel_dimms: tuple[int, ...]   # in channel order A to L
    channels_populated: int
    channels_with_one: int
    channels_with_two: int
    capacity_gb: int
    bus_mts: int
    bandwidth_gbps: float
    balanced: bool
    dell_allowed: bool


def slots_for(count: int) -> tuple[int, ...]:
    """The slots Dell's population table fills for an allowed DIMM count."""
    if count == 0:
        return ()
    if count in ONE_DPC_COUNTS:
        return ONE_DPC_ORDER[:count]
    if count in TWO_DPC_COUNTS:
        return TWO_DPC_ORDER[:count]
    raise ValueError(f"Dell's manual does not allow {count} DIMMs in an R6715")


def channel_dimms(slots: Sequence[int]) -> tuple[int, ...]:
    """DIMMs on each channel, A to L, for a set of filled slots."""
    filled = set(slots)
    if len(filled) != len(slots) or not filled <= set(range(1, SLOTS_TOTAL + 1)):
        raise ValueError(f"not a set of slots from 1 to {SLOTS_TOTAL}: {list(slots)}")
    return tuple(sum(s in filled for s in CHANNEL_SLOTS[ch]) for ch in CHANNELS)


def bandwidth_gbps(channels: int, mts: int) -> float:
    """The ceiling: channels x millions of transfers a second x 8 bytes,
    in GB/s. Arithmetic, not a measurement."""
    return round(channels * mts * BYTES_PER_TRANSFER / 1000, 1)


def bus_mts(per_channel: Sequence[int], dimm_gb: int) -> int:
    """The speed the memory bus runs at. Zero with nothing installed, the
    one-DIMM-per-channel speed while no channel is doubled, and the module's
    two-DIMMs-per-channel speed as soon as any channel is."""
    if not any(per_channel):
        return 0
    if max(per_channel) >= 2:
        return RDIMMS[dimm_gb].two_dpc_mts
    return ONE_DPC_MTS


def evaluate(slots: Sequence[int], dimm_gb: int) -> Population:
    """Capacity, speed, bandwidth ceiling and the two flags for any set of
    filled slots, allowed by Dell or not. Every number in the trace comes
    from here."""
    if dimm_gb not in RDIMMS:
        raise ValueError(f"Dell lists no {dimm_gb} GB RDIMM for the R6715")
    per_channel = channel_dimms(slots)
    populated = sum(1 for n in per_channel if n)
    count = len(slots)
    mts = bus_mts(per_channel, dimm_gb)
    allowed_count = count == 0 or count in ONE_DPC_COUNTS + TWO_DPC_COUNTS
    return Population(
        dimm_gb=dimm_gb,
        slots=tuple(slots),
        channel_dimms=per_channel,
        channels_populated=populated,
        channels_with_one=sum(1 for n in per_channel if n == 1),
        channels_with_two=sum(1 for n in per_channel if n == 2),
        capacity_gb=count * dimm_gb,
        bus_mts=mts,
        bandwidth_gbps=bandwidth_gbps(populated, mts),
        balanced=len({n for n in per_channel if n}) <= 1,
        dell_allowed=allowed_count and set(slots) == set(slots_for(count)),
    )


def lane_gbps(per_channel: int, mts: int) -> float:
    """One channel's share of the ceiling: MT/s x 8 bytes, in GB/s, and
    nothing for a channel with no DIMM. The populated lanes add up to
    ``bandwidth_gbps`` (DCI-366)."""
    return bandwidth_gbps(1, mts) if per_channel else 0.0


def sweep_seconds(capacity_gb: int, ceiling_gbps: float) -> float | None:
    """Seconds to read every installed byte once at the bandwidth ceiling:
    capacity over ceiling. A ceiling like the bandwidth it is built from, not
    a measurement: real throughput is lower, so a real pass takes longer.
    ``None`` with no memory installed."""
    if not capacity_gb or not ceiling_gbps:
        return None
    return capacity_gb / ceiling_gbps


def peak_bandwidth_gbps() -> float:
    """The most this machine's memory can carry: all twelve channels at the
    one-DIMM-per-channel speed."""
    return bandwidth_gbps(CHANNEL_COUNT, ONE_DPC_MTS)


def kits() -> list[KitRow]:
    """Every module size Dell lists, at twelve DIMMs and at twenty-four."""
    rows = []
    for gb, dimm in sorted(RDIMMS.items()):
        one = evaluate(slots_for(CHANNEL_COUNT), gb)
        two = evaluate(slots_for(SLOTS_TOTAL), gb)
        rows.append(
            KitRow(
                dimm_gb=gb,
                rank=dimm.rank,
                one_dpc_capacity_gb=one.capacity_gb,
                one_dpc_mts=one.bus_mts,
                one_dpc_bandwidth_gbps=one.bandwidth_gbps,
                two_dpc_capacity_gb=two.capacity_gb,
                two_dpc_mts=two.bus_mts,
                two_dpc_bandwidth_gbps=two.bandwidth_gbps,
                bandwidth_loss_percent=round(
                    100 * (1 - two.bandwidth_gbps / one.bandwidth_gbps), 1
                ),
                needs_high_performance_fans=dimm.needs_hpr_fans,
            )
        )
    return rows


def contrast_target_gb() -> int:
    """The capacity the contrast panel compares at: the trace's full board."""
    return evaluate(slots_for(SLOTS_TOTAL), TRACE_DIMM_GB).capacity_gb


def contrast() -> list[ContrastRow]:
    """The trace's capacity target on this machine, two ways, and on the two
    sibling twins. The siblings' channel counts and speeds are copied from
    those twins with their sources; their rows say what is not published."""
    target = contrast_target_gb()
    two = evaluate(slots_for(SLOTS_TOTAL), TRACE_DIMM_GB)
    one = evaluate(slots_for(CHANNEL_COUNT), DENSER_DIMM_GB)
    assert one.capacity_gb == two.capacity_gb == target
    r7725_module = target // R7725_CHANNELS
    return [
        ContrastRow(
            id="r6715-two-per-channel",
            machine="PowerEdge R6715, two DIMMs per channel",
            sockets=SOCKETS,
            channels=two.channels_populated,
            how=f"{len(two.slots)} x {TRACE_DIMM_GB} GB",
            capacity_gb=two.capacity_gb,
            mts=two.bus_mts,
            bandwidth_gbps=two.bandwidth_gbps,
            basis="sourced",
            note="Dell's supported memory matrix: 2R modules run at 4,000 MT/s with two on a channel.",
        ),
        ContrastRow(
            id="r6715-one-per-channel",
            machine="PowerEdge R6715, one DIMM per channel",
            sockets=SOCKETS,
            channels=one.channels_populated,
            how=f"{len(one.slots)} x {DENSER_DIMM_GB} GB",
            capacity_gb=one.capacity_gb,
            mts=one.bus_mts,
            bandwidth_gbps=one.bandwidth_gbps,
            basis="sourced",
            note=(
                "Same capacity at the full speed. Dell's thermal matrix asks for "
                "high-performance fans with 128 GB modules, and twelve slots stay empty."
            ),
        ),
        ContrastRow(
            id="r7725",
            machine="PowerEdge R7725",
            twin_directory="DellPowerEdgeR7725",
            twin_port=5240,
            sockets=R7725_SOCKETS,
            channels=R7725_CHANNELS,
            how=f"{R7725_CHANNELS} x {r7725_module} GB, one per channel on two processors",
            capacity_gb=R7725_CHANNELS * r7725_module,
            mts=R7725_MTS,
            bandwidth_gbps=bandwidth_gbps(R7725_CHANNELS, R7725_MTS),
            basis="illustrative",
            note=(
                "Channel count and the 6,400 MT/s ceiling are Dell's; the module size is "
                "this twin's. The ceiling is split across two sockets, and past its "
                "slots this machine adds memory on CXL cards."
            ),
        ),
        ContrastRow(
            id="r9810",
            machine="PowerEdge R9810",
            twin_directory="DellPowerEdgeR9810",
            twin_port=5248,
            sockets=R9810_SOCKETS,
            channels=R9810_CHANNELS,
            how="No module list or capacity published",
            capacity_gb=0,
            mts=R9810_MTS,
            bandwidth_gbps=bandwidth_gbps(R9810_CHANNELS, R9810_MTS),
            basis="unpublished",
            note=(
                "Announced for 2027. Sixteen channels and 12,800 MT/s are reported "
                "figures; Dell has published no capacity, so this row has none."
            ),
        ),
    ]


# --- Upgrading a part-filled board --------------------------------------------

#: Every DIMM count Dell allows in a server that has memory.
UPGRADE_COUNTS = ONE_DPC_COUNTS + TWO_DPC_COUNTS


def upgrades(count: int, dimm_gb: int, target_gb: int = 0) -> list[UpgradeOption]:
    """Every build Dell allows that holds at least ``target_gb``, seen from a
    server that has ``count`` modules of ``dimm_gb``: what stays, what is
    bought and what comes out. One module size per build (Dell supports no
    mixing), so a change of size keeps nothing. Highest bandwidth first, then
    fewest modules bought.

    Each new build is laid out as Dell's order for a fresh fill. The manual
    states no rule for adding to a populated server (the twin's assumption),
    so a kept module whose slot the new layout leaves empty is counted as
    moved. A raise of ``ValueError`` means the starting build is not one Dell
    allows."""
    if count not in UPGRADE_COUNTS:
        raise ValueError(f"Dell's manual does not allow {count} DIMMs in an R6715")
    if dimm_gb not in RDIMMS:
        raise ValueError(f"Dell lists no {dimm_gb} GB RDIMM for the R6715")
    start = evaluate(slots_for(count), dimm_gb)
    old = set(start.slots)

    options = []
    for gb, module in RDIMMS.items():
        for n in UPGRADE_COUNTS:
            if n * gb < target_gb:
                continue
            pop = evaluate(slots_for(n), gb)
            new = set(pop.slots)
            same = gb == dimm_gb
            kept = min(count, n) if same else 0
            in_place = sorted(old & new) if same else []
            # Kept modules whose slot is not in the new layout go into the
            # lowest-numbered new slots that were empty.
            moved_to = sorted(new - old)[: kept - len(in_place)] if same else []
            options.append(
                UpgradeOption(
                    id=f"{n}x{gb}",
                    count=n,
                    dimm_gb=gb,
                    capacity_gb=pop.capacity_gb,
                    kept=kept,
                    bought=n - kept,
                    pulled=count - kept,
                    moved=len(moved_to),
                    bus_mts=pop.bus_mts,
                    bandwidth_gbps=pop.bandwidth_gbps,
                    bandwidth_change_percent=round(
                        100 * (pop.bandwidth_gbps / start.bandwidth_gbps - 1), 1
                    ),
                    needs_hpr_fans=module.needs_hpr_fans,
                    kept_slots=in_place,
                    moved_slots=moved_to,
                    new_slots=sorted(new - set(in_place) - set(moved_to)),
                )
            )
    options.sort(
        key=lambda o: (-o.bandwidth_gbps, o.bought, o.pulled, o.capacity_gb, o.dimm_gb)
    )
    return options


def upgrade_plan(count: int, dimm_gb: int, target_gb: int = 0) -> UpgradePlan:
    """``upgrades`` with the starting build beside it, and a sentence when no
    build reaches the target."""
    options = upgrades(count, dimm_gb, target_gb)
    start = evaluate(slots_for(count), dimm_gb)
    sentence = ""
    if not options:
        sentence = (
            f"No build Dell allows holds {target_gb:,} GB. The most is "
            f"{MAX_CAPACITY_GB:,} GB, {SLOTS_TOTAL} x {LARGEST_GB} GB."
        )
    return UpgradePlan(
        start=UpgradeStart(
            count=count,
            dimm_gb=dimm_gb,
            capacity_gb=start.capacity_gb,
            bus_mts=start.bus_mts,
            bandwidth_gbps=start.bandwidth_gbps,
            needs_hpr_fans=RDIMMS[dimm_gb].needs_hpr_fans,
            slots=list(start.slots),
        ),
        target_gb=target_gb,
        options=options,
        sentence=sentence,
        counts=list(UPGRADE_COUNTS),
        sizes_gb=sorted(RDIMMS),
    )


def slot_id(slot: int) -> str:
    """The anatomy region id of DIMM slot A<slot>."""
    return f"slot-a{slot}"


def _state(step: int, pop: Population, **kw) -> PopulateState:
    """Build a state from an evaluated population, so no step can state a
    capacity, a speed or a flag independently of ``evaluate()``."""
    count = len(pop.slots)
    first = sum(1 for s in pop.slots if s <= CHANNEL_COUNT)
    return PopulateState(
        step=step,
        active_regions=[slot_id(s) for s in sorted(pop.slots)] + (["cpu"] if count else []),
        dimm_gb=pop.dimm_gb,
        dimm_rank=RDIMMS[pop.dimm_gb].rank,
        dimms_installed=count,
        slots=list(pop.slots),
        channel_dimms=list(pop.channel_dimms),
        channels_populated=pop.channels_populated,
        channels_with_one=pop.channels_with_one,
        channels_with_two=pop.channels_with_two,
        first_slots_filled=first,
        second_slots_filled=count - first,
        slots_empty=SLOTS_TOTAL - count,
        slots_total=SLOTS_TOTAL,
        capacity_gb=pop.capacity_gb,
        bus_mts=pop.bus_mts,
        bandwidth_gbps=pop.bandwidth_gbps,
        bandwidth_percent_of_peak=round(100 * pop.bandwidth_gbps / peak_bandwidth_gbps(), 1),
        balanced=pop.balanced,
        dell_allowed=pop.dell_allowed,
        **kw,
    )


def simulate() -> list[PopulateState]:
    """An empty board to 24 DIMMs, then the same capacity from twelve."""
    gb = TRACE_DIMM_GB

    def at(count: int) -> Population:
        return evaluate(slots_for(count), gb)

    odd = evaluate(ONE_DPC_ORDER + (CHANNEL_SLOTS["A"][1],), gb)
    denser = evaluate(slots_for(CHANNEL_COUNT), DENSER_DIMM_GB)

    return [
        _state(
            0,
            at(0),
            phase="empty",
            label="An empty board",
            description=L(
                novice=(
                    "This is a server one rack unit tall, about 4.3 "
                    "centimetres, with a single large processor in the "
                    "middle. Memory comes as sticks called DIMMs that plug "
                    "into slots beside the processor. The processor has "
                    "twelve separate paths to memory, called channels, and "
                    "this board puts two slots on every channel, so there "
                    "are 24 slots. In the drawing the slots stand in pairs: "
                    "the two slots of a pair share one channel. One slot of "
                    "each pair has a white latch and the other a black one. "
                    "No memory is installed yet, so every number reads zero."
                ),
                standard=(
                    "A 1U PowerEdge R6715 with no memory installed. One AMD "
                    "EPYC 9005 processor, twelve DDR5 memory channels, and "
                    "two DIMM slots on each channel: 24 slots. The map draws "
                    "each channel as a pair of slots, the white-tab slot "
                    "first and the black-tab slot beside it. This trace "
                    "fills them with 64 GB dual-rank RDIMMs, an illustrative "
                    "choice from Dell's supported list, in the order Dell's "
                    "manual gives. Capacity, bus speed and bandwidth read "
                    "zero."
                ),
                expert=(
                    "R6715, 1S EPYC 9005, 12 channels x 2 slots, empty. "
                    "Trace module: 64 GB 2R RDIMM."
                ),
            ),
            cycle_cost=1,
        ),
        _state(
            1,
            at(1),
            phase="filling",
            label="The first DIMM, in slot A1",
            description=L(
                novice=(
                    "The first memory stick goes into the slot Dell names "
                    "A1, which has a white latch. Dell's rule is to fill "
                    "the white-latch slots first. The server can now start, "
                    "with 64 gigabytes of memory. Only one of the twelve "
                    "channels has anything on it, so the processor can "
                    "reach memory along one path only. That path runs at "
                    "5,200 million transfers a second, and each transfer "
                    "carries 8 bytes, so at most 41.6 gigabytes can move "
                    "each second."
                ),
                standard=(
                    "One 64 GB RDIMM in A1, the first white-tab slot. Dell "
                    "requires at least one DIMM and says to fill the "
                    "white-tab slots first. One channel is populated, at "
                    "5,200 MT/s: the DIMM is rated 6,400 MT/s, and 5,200 is "
                    "what this server runs it at. The bandwidth ceiling is "
                    "one channel x 5,200 MT/s x 8 bytes, 41.6 GB/s. It is "
                    "arithmetic, not a measurement."
                ),
                expert="1 DIMM (A1): 64 GB, 1 channel at 5,200 MT/s, 41.6 GB/s ceiling.",
            ),
        ),
        _state(
            2,
            at(2),
            phase="filling",
            label="Two DIMMs, two channels",
            description=L(
                novice=(
                    "A second stick goes into slot A2. It sits on a "
                    "different channel from the first, so the processor "
                    "now has two paths to memory. Twice the memory, and "
                    "twice as much can move each second: 128 gigabytes, "
                    "and 83.2 gigabytes a second. While each new stick "
                    "gets a channel of its own, the amount of memory and "
                    "the amount that can move grow together."
                ),
                standard=(
                    "A second DIMM in A2, which is on channel G, not on "
                    "channel A with the first. Two channels, each with one "
                    "DIMM, both at 5,200 MT/s: 128 GB and an 83.2 GB/s "
                    "ceiling. While every DIMM lands on its own channel, "
                    "capacity and bandwidth rise in step."
                ),
                expert="2 DIMMs (A1, A2): 128 GB, 2 channels, 83.2 GB/s.",
            ),
        ),
        _state(
            3,
            at(4),
            phase="filling",
            label="Four DIMMs",
            description=L(
                novice=(
                    "Dell allows 1, 2, 4, 6, 8, 10 or 12 sticks while each "
                    "channel has at most one, and it does not support "
                    "three. So the next build has four sticks, on four "
                    "channels: 256 gigabytes, and 166.4 gigabytes a second "
                    "at most. Eight channels still have nothing on them."
                ),
                standard=(
                    "Four DIMMs in A1 to A4. Dell's population table allows "
                    "1, 2, 4, 6, 8, 10 or 12 DIMMs at one per channel, and "
                    "states that three is not supported. Four channels at "
                    "5,200 MT/s: 256 GB, 166.4 GB/s. Eight channels are "
                    "still empty."
                ),
                expert="4 DIMMs: 256 GB, 4 channels, 166.4 GB/s. Three is unsupported.",
            ),
        ),
        _state(
            4,
            at(6),
            phase="filling",
            label="Six DIMMs, half the channels",
            description=L(
                novice=(
                    "Six sticks, on six of the twelve channels. The server "
                    "has 384 gigabytes and can move at most 249.6 gigabytes "
                    "a second, exactly half of what all twelve channels "
                    "could carry. A server sold with six sticks is a "
                    "server working with half of its paths to memory."
                ),
                standard=(
                    "Six DIMMs, six channels: 384 GB and a 249.6 GB/s "
                    "ceiling, half of what twelve channels at this speed "
                    "carry. Empty channels are bandwidth the processor has "
                    "and the build does not use."
                ),
                expert="6 DIMMs: 384 GB, 6 channels, 249.6 GB/s, 50% of peak.",
            ),
        ),
        _state(
            5,
            at(8),
            phase="filling",
            label="Eight DIMMs",
            description=L(
                novice=(
                    "Eight sticks on eight channels: 512 gigabytes, and "
                    "332.8 gigabytes a second at most. Remember this "
                    "build's 512 gigabytes on eight channels. Later the "
                    "trace reaches a build that also uses eight channels "
                    "and holds twice as much, and you can compare how much "
                    "each can move."
                ),
                standard=(
                    "Eight DIMMs, eight channels at 5,200 MT/s: 512 GB, "
                    "332.8 GB/s. Keep this figure in mind. The 16-DIMM "
                    "build later in the trace also uses eight channels."
                ),
                expert="8 DIMMs: 512 GB, 8 channels, 332.8 GB/s.",
            ),
        ),
        _state(
            6,
            at(10),
            phase="filling",
            label="Ten DIMMs",
            description=L(
                novice=(
                    "Ten sticks on ten channels: 640 gigabytes, and 416 "
                    "gigabytes a second at most. Two white-latch slots are "
                    "still empty, which means two of the processor's paths "
                    "to memory still carry nothing."
                ),
                standard=(
                    "Ten DIMMs, ten channels: 640 GB, 416.0 GB/s. Two "
                    "white-tab slots, and so two channels, remain empty."
                ),
                expert="10 DIMMs: 640 GB, 10 channels, 416.0 GB/s.",
            ),
        ),
        _state(
            7,
            at(12),
            phase="onedpc",
            label="Twelve DIMMs: one on every channel",
            description=L(
                novice=(
                    "Twelve sticks, one in every white-latch slot. Every "
                    "channel now has exactly one stick, and all twelve "
                    "paths to memory are in use at 5,200 million transfers "
                    "a second. The server has 768 gigabytes and can move at "
                    "most 499.2 gigabytes a second. That second number is "
                    "the highest this machine will ever show. Twelve slots, "
                    "the ones with black latches, are still empty. The "
                    "rest of the trace is about what filling them costs."
                ),
                standard=(
                    "Twelve DIMMs, one per channel (1DPC), every white-tab "
                    "slot full. All twelve channels run at 5,200 MT/s: "
                    "768 GB and a 499.2 GB/s ceiling, the peak for this "
                    "machine with any module Dell lists. The twelve "
                    "black-tab slots are empty. Every further gigabyte in "
                    "this trace is bought with part of this bandwidth."
                ),
                expert="12 DIMMs, 1DPC: 768 GB, 12 x 5,200 MT/s, 499.2 GB/s. Peak.",
            ),
            cycle_cost=3,
        ),
        _state(
            8,
            odd,
            phase="odd",
            label="A thirteenth DIMM: not a build Dell allows",
            description=L(
                novice=(
                    "It is tempting to add just one more stick, in the "
                    "black-latch slot A13 beside A1. Dell's manual does not "
                    "allow thirteen sticks, and this step shows why. "
                    "Channel A now carries two sticks and the other eleven "
                    "carry one, so the channels no longer match: the build "
                    "is unbalanced. In this twin's model the whole memory "
                    "system runs at one speed, set by its most loaded "
                    "channel, so every channel drops to 4,000 million "
                    "transfers a second. One stick added 64 gigabytes, "
                    "about 8 percent more memory, and took away about 23 "
                    "percent of what can move each second. Dell gives no "
                    "speed for this build, so the 4,000 here is the twin's "
                    "reading, not Dell's number."
                ),
                standard=(
                    "A thirteenth DIMM in A13, the black-tab slot on "
                    "channel A. Dell's table does not allow 13 DIMMs, and "
                    "its guidelines say unbalanced configurations lose "
                    "performance and that channels should be populated "
                    "identically. Channel A has two DIMMs and eleven "
                    "channels have one, so the balance flag is off. Dell "
                    "publishes no speed for a build it does not allow. The "
                    "twin's reading is that the memory bus trains to one "
                    "speed for the socket, so the doubled channel's "
                    "4,000 MT/s applies to all twelve: 832 GB, and a "
                    "ceiling of 384.0 GB/s. That is 8% more capacity for "
                    "23% less bandwidth."
                ),
                expert=(
                    "13 DIMMs (A13 added): not allowed, unbalanced (1 x "
                    "2DPC, 11 x 1DPC). Modelled bus 4,000 MT/s: 832 GB, "
                    "384.0 GB/s. Speed is the twin's reading."
                ),
            ),
            cycle_cost=2,
        ),
        _state(
            9,
            at(16),
            phase="doubling",
            label="Sixteen DIMMs: eight channels, two on each",
            description=L(
                novice=(
                    "The next build Dell allows has sixteen sticks, and it "
                    "is not the twelve plus four more. Dell's list for "
                    "this build fills both slots of a channel before "
                    "moving on, so sixteen sticks sit two to a channel on "
                    "eight channels, and four channels are left empty. "
                    "That means taking four sticks out of slots A9 to A12 "
                    "and moving them. Every channel in use matches again, "
                    "so the build is balanced. It holds 1,024 gigabytes. "
                    "But only eight paths carry memory, and each runs at "
                    "the slower 4,000, so at most 256 gigabytes can move "
                    "each second: about half of what the twelve-stick "
                    "build could move."
                ),
                standard=(
                    "Dell allows 16, 20 or 24 DIMMs once a channel holds "
                    "two, and lists the slots in the order A1, A13, A2, "
                    "A14 and so on: both slots of a channel, then the next "
                    "channel. Read that way, 16 DIMMs is eight channels "
                    "with two each and four channels empty, so four DIMMs "
                    "leave A9 to A12. It is balanced and allowed: "
                    "1,024 GB. Two dual-rank DIMMs on a channel run at "
                    "4,000 MT/s, and eight channels x 4,000 x 8 bytes is "
                    "256.0 GB/s, 51% of the 12-DIMM ceiling and less than "
                    "the 8-DIMM build's 332.8 GB/s on the same eight "
                    "channels. The slot reading is this twin's; Dell's "
                    "table gives the order and the counts."
                ),
                expert=(
                    "16 DIMMs = 8 channels x 2DPC (Dell's list order), 4 "
                    "channels empty: 1,024 GB, 4,000 MT/s, 256.0 GB/s, 51% "
                    "of peak."
                ),
            ),
            cycle_cost=2,
        ),
        _state(
            10,
            at(20),
            phase="doubling",
            label="Twenty DIMMs: ten channels, two on each",
            description=L(
                novice=(
                    "Twenty sticks, two on each of ten channels, with two "
                    "channels empty. The server has 1,280 gigabytes. Ten "
                    "paths at the slower speed can move at most 320 "
                    "gigabytes a second. That is more memory than the "
                    "twelve-stick build and still much less movement."
                ),
                standard=(
                    "Twenty DIMMs: ten channels at two per channel, two "
                    "channels empty. 1,280 GB at 4,000 MT/s, a 320.0 GB/s "
                    "ceiling, 64% of the 12-DIMM figure."
                ),
                expert="20 DIMMs = 10 x 2DPC: 1,280 GB, 320.0 GB/s, 64% of peak.",
            ),
        ),
        _state(
            11,
            at(24),
            phase="twodpc",
            label="Twenty-four DIMMs: two on every channel",
            description=L(
                novice=(
                    "Every slot is full: 24 sticks, two on each of the "
                    "twelve channels. The server holds 1,536 gigabytes, "
                    "exactly twice what twelve sticks held. All twelve "
                    "paths to memory are in use again, but each now runs "
                    "at 4,000 million transfers a second, not 5,200, "
                    "because two sticks share every path. At most 384 "
                    "gigabytes can move each second, against 499.2 with "
                    "twelve sticks. Filling the second slot of every "
                    "channel doubled the memory and gave up about 23 "
                    "percent of the speed. Whether that is a good trade "
                    "depends on the work: a job that needs more memory "
                    "than 768 gigabytes cannot run in less, and a job that "
                    "fits in 768 runs its memory faster without the extra "
                    "sticks."
                ),
                standard=(
                    "24 DIMMs, two per channel (2DPC), every slot full. "
                    "Capacity is 1,536 GB, double the 1DPC build. All "
                    "twelve channels are populated, and each runs at "
                    "4,000 MT/s, the speed Dell's supported memory matrix "
                    "gives dual-rank RDIMMs at two per channel. The "
                    "ceiling is 12 x 4,000 x 8 bytes, 384.0 GB/s, against "
                    "499.2 GB/s at twelve DIMMs: twice the capacity for "
                    "23% less bandwidth. With single-rank 16 GB modules "
                    "the 2DPC speed is 4,400 MT/s and the loss is 15%. "
                    "Bandwidth here is the arithmetic ceiling; a real "
                    "workload sees less in both builds."
                ),
                expert=(
                    "24 DIMMs, 2DPC: 1,536 GB, 12 x 4,000 MT/s, 384.0 GB/s "
                    "vs 499.2 at 1DPC. 2x capacity, -23% bandwidth "
                    "ceiling (2R); 1R 16 GB runs 4,400, -15%."
                ),
            ),
            cycle_cost=4,
        ),
        _state(
            12,
            denser,
            phase="denser",
            label="The same 1,536 GB from twelve 128 GB DIMMs",
            description=L(
                novice=(
                    "There is another way to reach 1,536 gigabytes. Take "
                    "all 24 sticks out and fit twelve sticks that each "
                    "hold twice as much, 128 gigabytes. Every channel has "
                    "one stick again, so every path runs at 5,200 and the "
                    "server can move 499.2 gigabytes a second, the same as "
                    "the best build before. Same memory, full speed. It is "
                    "not free. Bigger sticks cost more for each gigabyte, "
                    "Dell's cooling table asks for stronger fans with "
                    "them, and the machine tops out sooner: this path ends "
                    "at twelve of the biggest sticks, half of the 6 "
                    "terabytes that 24 can hold."
                ),
                standard=(
                    "The same 1,536 GB from twelve 128 GB RDIMMs at one "
                    "per channel. All twelve channels run at 5,200 MT/s "
                    "and the ceiling is back to 499.2 GB/s. The costs are "
                    "elsewhere. Dell's thermal restriction matrix lists "
                    "the high-performance silver fan for 96 GB and larger "
                    "modules in every configuration, larger modules cost "
                    "more per gigabyte (no price is modelled here), and "
                    "one DIMM per channel stops at 12 x 256 GB, 3 TB, "
                    "where two per channel reach Dell's 6 TB maximum."
                ),
                expert=(
                    "12 x 128 GB, 1DPC: 1,536 GB at 5,200 MT/s, "
                    "499.2 GB/s. HPR Silver fans per Dell's thermal "
                    "matrix; 1DPC ceiling is 3 TB of the 6 TB."
                ),
            ),
            cycle_cost=3,
        ),
    ]
