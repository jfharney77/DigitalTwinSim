"""Pure memory engine for the Dell PowerEdge R770AP.

``simulate()`` returns the deterministic trace of one R770AP: its 24 DIMM
slots filled, the memory trained, then a STREAM-triad-like kernel run on
one socket with cores added eight at a time, and last the dashed MRDIMM
counterfactual. Same purity rule as every twin: no FastAPI, no I/O, no
timers, no randomness. Every number comes from ``app/memory.py``.

The one idea is **the AP buys channels, not capacity**. Each socket has
twelve DDR5 channels and the board gives each channel one slot, so every
slot is a channel and the ceiling is 24 DIMMs, 3 TB. At 6,400 MT/s a socket
peaks at 614.4 GB/s, 1.5 times the R770's 409.6. The cores grew too, from 86
to 128, so per core the AP has 4.80 GB/s against the R770's 4.76.

Sourced, estimated and illustrative figures are split in ``memory.py`` and
README.md. The fill order on the populate steps (four channels a socket,
then eight, then twelve) is illustrative: Dell's R770AP population rules
were not read.
"""

from __future__ import annotations

from .leveling import L
from .memory import (
    B_CORE_GBPS,
    CHANNELS_PER_SOCKET,
    CORES_PER_SOCKET,
    ETA,
    MRDIMM_MTS,
    R770_CHANNELS_PER_SOCKET,
    R770_CORES_PER_SOCKET,
    R770_MTS,
    RDIMM_MTS,
    SLOTS_TOTAL,
    SOCKETS,
    TRACE_DIMM_GB,
    delivered_gbps,
    knee_cores,
    peak_gbps,
    per_core,
    processor_watts,
    ridge_flop_per_byte,
    sustained_gbps,
)
from .models import PopulateState

__all__ = [
    "SOCKET_LETTERS", "slot_id", "slots_for", "simulate", "FILL_STEPS", "CORE_STEPS",
    "R770_GBPS_PER_CORE",
]

#: Socket 1's slots are labelled A1 to A12 and socket 2's B1 to B12 (the
#: twin's labels; Dell's slot-location figure for the R770AP was not read).
SOCKET_LETTERS = "AB"
#: Channels per socket filled on each populate step (illustrative order).
FILL_STEPS = (4, 8, 12)
#: Cores on socket 1 for the scale steps: 8 to 128 in eights.
CORE_STEPS = tuple(range(8, CORES_PER_SOCKET + 1, 8))
R770_GBPS_PER_CORE = per_core(R770_CHANNELS_PER_SOCKET, R770_MTS, R770_CORES_PER_SOCKET)


def slot_id(socket: int, channel: int) -> str:
    """Region id of a slot: socket 1 or 2, channel 1 to 12."""
    return f"slot-{SOCKET_LETTERS[socket - 1].lower()}{channel}"


def slots_for(channels_per_socket: int) -> list[str]:
    """The slots filled when each socket has ``channels_per_socket`` DIMMs."""
    return [slot_id(s, c) for s in range(1, SOCKETS + 1) for c in range(1, channels_per_socket + 1)]


def _state(step: int, phase: str, label: str, description: str, *, per_socket: int,
           mts: int, cores: int, lit: list[str], cycle_cost: int = 1,
           counterfactual: bool = False) -> PopulateState:
    slots = slots_for(per_socket)
    peak = peak_gbps(per_socket, mts)
    pc = per_core(per_socket, mts, CORES_PER_SOCKET)
    return PopulateState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=lit,
        dimm_gb=TRACE_DIMM_GB,
        dimms_installed=len(slots),
        slots=slots,
        channels_populated=len(slots),
        channels_populated_per_socket=per_socket,
        dimms_per_channel=1 if slots else 0,
        slots_filled=len(slots),
        slots_empty=SLOTS_TOTAL - len(slots),
        slots_total=SLOTS_TOTAL,
        capacity_gb=len(slots) * TRACE_DIMM_GB,
        bus_mts=mts,
        peak_gbps_per_socket=peak,
        peak_gbps_system=round(peak * SOCKETS, 2),
        gbps_per_core=pc,
        r770_gbps_per_core=R770_GBPS_PER_CORE,
        gbps_per_core_vs_r770=round(pc / R770_GBPS_PER_CORE, 3) if pc else 0.0,
        cores_active=cores,
        delivered_gbps=delivered_gbps(cores, per_socket, mts),
        sustained_ceiling_gbps=sustained_gbps(per_socket, mts),
        knee_cores=knee_cores(per_socket, mts),
        ridge_flop_per_byte=ridge_flop_per_byte(CORES_PER_SOCKET, per_socket, mts),
        processor_watts=processor_watts(cores),
        counterfactual=counterfactual,
        mrdimm_peak_gbps_per_socket=peak_gbps(CHANNELS_PER_SOCKET, MRDIMM_MTS) if counterfactual else 0.0,
        mrdimm_gbps_per_core=per_core(CHANNELS_PER_SOCKET, MRDIMM_MTS, CORES_PER_SOCKET) if counterfactual else 0.0,
        cycle_cost=cycle_cost,
    )


def _fill_text(n: int) -> tuple[str, str]:
    cap = 2 * n * TRACE_DIMM_GB
    peak = peak_gbps(n, RDIMM_MTS)
    if n == CHANNELS_PER_SOCKET:
        label = "Twenty-four DIMMs: every slot is a channel"
        desc = L(
            novice=(
                f"Every slot is now full: twelve memory sticks on each of "
                f"the two processors, {2 * n * TRACE_DIMM_GB:,} GB in all, "
                f"which is Dell's 3 TB limit. On most servers some slots "
                f"share a path to the processor. Here none do: each of the "
                f"24 slots is a path of its own, called a channel. So there "
                f"is no way to add memory by doubling up on a path. The "
                f"extra paths are what this model was built for, not extra "
                f"room. Each processor can now move at most {peak} gigabytes "
                f"a second, before the memory is even switched on and tested."
            ),
            standard=(
                f"All 24 slots hold a {TRACE_DIMM_GB} GB RDIMM: twelve "
                f"channels a socket, one DIMM on each, {cap:,} GB, Dell's "
                f"3 TB ceiling. The board has one slot per channel, so "
                f"there is no second slot to fill and no two-DIMMs-per-"
                f"channel build. Every slot is a channel. The arithmetic "
                f"ceiling per socket is 12 x 6,400 MT/s x 8 bytes = "
                f"{peak} GB/s once trained."
            ),
            expert=f"24 x {TRACE_DIMM_GB} GB, 1DPC on 2 x 12 channels: {cap:,} GB (3 TB). Ceiling {peak} GB/s a socket.",
        )
        return label, desc
    if n == R770_CHANNELS_PER_SOCKET:
        label = "Sixteen DIMMs: the R770's channel count, the AP's cores"
        desc = L(
            novice=(
                f"Eight sticks on each processor, {cap:,} GB in all. Eight "
                f"paths to memory per processor is what the ordinary R770 "
                f"has. But this processor can have up to 128 cores, not 86, "
                f"so with only eight paths filled each core's share of the "
                f"traffic would be smaller than on the R770. The four empty "
                f"slots per processor are four unused paths."
            ),
            standard=(
                f"Eight DIMMs a socket, {cap:,} GB: the R770 twin's eight "
                f"channels a socket. With 128 cores behind them the ceiling "
                f"per core would be {per_core(n, RDIMM_MTS, CORES_PER_SOCKET):.2f} "
                f"GB/s, below the R770's {R770_GBPS_PER_CORE:.2f}. The fill "
                f"order is illustrative; Dell's R770AP population rules "
                f"were not read."
            ),
            expert=f"8/socket, {cap:,} GB: {peak} GB/s ceiling a socket, {per_core(n, RDIMM_MTS, CORES_PER_SOCKET):.2f} GB/s a core at 128 cores.",
        )
        return label, desc
    label = f"{2 * n} DIMMs: {n} channels a socket"
    desc = L(
        novice=(
            f"Memory sticks go in, {n} on each processor, {cap:,} GB in "
            f"all. Each stick lands on its own path to the processor, so "
            f"every stick added opens another path. With {n} of 12 paths "
            f"in use, each processor can move at most {peak} gigabytes a "
            f"second once the memory is running."
        ),
        standard=(
            f"{2 * n} x {TRACE_DIMM_GB} GB RDIMMs, {n} channels a socket, "
            f"{cap:,} GB. Each DIMM is the only one on its channel, so "
            f"every DIMM adds a channel and the ceiling per socket grows "
            f"with it: {n} x 6,400 x 8 = {peak} GB/s. The order is "
            f"illustrative; Dell's population rules for the R770AP were "
            f"not read."
        ),
        expert=f"{2 * n} DIMMs, {n}/socket: {cap:,} GB, {peak} GB/s ceiling a socket.",
    )
    return label, desc


def simulate() -> list[PopulateState]:
    """The default trace: off, populate, train, stream, scale, ghost."""
    full = slots_for(CHANNELS_PER_SOCKET)
    cpu = ["cpu-1"]
    out: list[PopulateState] = []

    out.append(_state(
        0, "off", "An empty board",
        L(
            novice=(
                "The server with no memory in it. Two processors sit in the "
                "middle, each with twelve memory slots beside it. Count "
                "them: 24 slots, and each one is wired as its own path to "
                "its processor. There is no slot that shares a path."
            ),
            standard=(
                "No DIMMs installed. Two Xeon 6 6900-series sockets, twelve "
                "DDR5 channels each, one slot per channel: 24 slots, 24 "
                "channels. Capacity, ceiling and cores are all zero."
            ),
            expert="Empty: 2 sockets x 12 channels x 1 slot. All counters 0.",
        ),
        per_socket=0, mts=0, cores=0, lit=[],
    ))

    for n in FILL_STEPS:
        label, desc = _fill_text(n)
        lit = slots_for(n) + ["cpu-1", "cpu-2"]
        out.append(_state(len(out), "populate", label, desc, per_socket=n, mts=RDIMM_MTS,
                          cores=0, lit=lit, cycle_cost=3 if n == CHANNELS_PER_SOCKET else 1))

    peak = peak_gbps(CHANNELS_PER_SOCKET, RDIMM_MTS)
    r770_peak = peak_gbps(R770_CHANNELS_PER_SOCKET, R770_MTS)
    pc = per_core(CHANNELS_PER_SOCKET, RDIMM_MTS, CORES_PER_SOCKET)
    out.append(_state(
        len(out), "train",
        "Trained at 6,400 MT/s: 1.5 times the R770 a socket, the same a core",
        L(
            novice=(
                f"The server switches the memory on and tests every path, a "
                f"step called training. All 24 paths pass at full speed. "
                f"Now compare with the ordinary R770. Each processor here "
                f"can move at most {peak} gigabytes a second, against the "
                f"R770's {r770_peak}: one and a half times as much. But this "
                f"processor also has 128 cores to feed, against the R770's "
                f"86. Share the traffic out and each core gets at most "
                f"{pc:.2f} gigabytes a second here and {R770_GBPS_PER_CORE:.2f} on "
                f"the R770. Almost exactly the same. The extra paths paid "
                f"for the extra cores, not for faster cores."
            ),
            standard=(
                f"Memory training brings all 24 channels up at 6,400 MT/s "
                f"with one DIMM each. The ceiling per socket is 12 x 6,400 "
                f"x 8 bytes = {peak} GB/s, against the R770 twin's 8 "
                f"channels at {r770_peak} GB/s: 1.5 times. The cores rose "
                f"from 86 to 128, 1.49 times, so the ceiling per core is "
                f"{pc:.2f} GB/s against the R770's {R770_GBPS_PER_CORE:.2f}. A "
                f"memory-bound job gets 1.5 times as much a socket and "
                f"about the same a core. Both are arithmetic ceilings, not "
                f"measurements."
            ),
            expert=(
                f"Trained, 24 x 1DPC at 6,400. Ceiling {peak} vs {r770_peak} GB/s a "
                f"socket (1.5x); {pc:.2f} vs {R770_GBPS_PER_CORE:.2f} GB/s a core (1.008x)."
            ),
        ),
        per_socket=CHANNELS_PER_SOCKET, mts=RDIMM_MTS, cores=0,
        lit=full + ["cpu-1", "cpu-2"], cycle_cost=6,
    ))

    sustained = sustained_gbps(CHANNELS_PER_SOCKET, RDIMM_MTS)
    knee = knee_cores(CHANNELS_PER_SOCKET, RDIMM_MTS)
    out.append(_state(
        len(out), "stream", "One core runs the triad",
        L(
            novice=(
                f"A test program starts on one core of the first processor. "
                f"It does almost no arithmetic: it reads two long lists of "
                f"numbers, combines them, and writes a third, so its speed "
                f"is set by memory. One core alone pulls about "
                f"{B_CORE_GBPS:g} gigabytes a second. That is our estimate, "
                f"not a published number: a single core can only ask for so "
                f"much data at once. Most of the {peak} gigabytes a second "
                f"the paths could carry goes unused."
            ),
            standard=(
                f"A STREAM-triad-like kernel (a = b + s x c: 2 FLOP per 24 "
                f"bytes) on one core of socket 1. One core pulls an "
                f"estimated {B_CORE_GBPS:g} GB/s, limited by the misses it "
                f"can keep in flight. The sustained ceiling is an estimated "
                f"{ETA:.0%} of peak, {sustained} GB/s, so the kernel stops "
                f"gaining at about {knee:g} cores. Both figures are this "
                f"twin's estimates."
            ),
            expert=f"Triad, 1 core: ~{B_CORE_GBPS:g} GB/s (est.). Sustained {sustained} GB/s (eta {ETA}); knee ~{knee:g} cores.",
        ),
        per_socket=CHANNELS_PER_SOCKET, mts=RDIMM_MTS, cores=1,
        lit=full[:CHANNELS_PER_SOCKET] + cpu,
    ))

    for cores in CORE_STEPS:
        got = delivered_gbps(cores, CHANNELS_PER_SOCKET, RDIMM_MTS)
        flat = cores * B_CORE_GBPS > sustained
        if cores == CORE_STEPS[-1]:
            label = "128 cores: the same bandwidth as 48"
            desc = L(
                novice=(
                    f"All 128 cores of the first processor are running the "
                    f"test. They get {got} gigabytes a second between them, "
                    f"exactly what 48 cores got. Past about {knee:g} cores "
                    f"the memory paths are full, and every extra core just "
                    f"waits its turn. For a job like this, the cores past "
                    f"that point add heat and nothing else."
                ),
                standard=(
                    f"128 cores deliver {got} GB/s, the same as 48: past the "
                    f"knee at about {knee:g} cores the channels are "
                    f"saturated and a memory-bound kernel gains nothing. The "
                    f"knee's position rests on the two estimates; that a "
                    f"knee exists does not."
                ),
                expert=f"128 cores: {got} GB/s, flat since ~{knee:g}. Saturated.",
            )
            cost = 4
        elif flat and cores - 8 < knee:
            label = f"{cores} cores: the channels are full"
            desc = L(
                novice=(
                    f"With {cores} cores running, the memory paths are now "
                    f"carrying all they can: {got} gigabytes a second. From "
                    f"here on, adding cores does not make this job faster."
                ),
                standard=(
                    f"{cores} cores: delivered {got} GB/s, the sustained "
                    f"ceiling. The knee at about {knee:g} cores is behind "
                    f"us; every further core adds nothing to this kernel."
                ),
                expert=f"{cores} cores: {got} GB/s = eta x peak. Past the knee.",
            )
            cost = 3
        else:
            label = f"{cores} cores on the triad"
            desc = L(
                novice=(
                    f"{cores} cores are running the test now, pulling "
                    f"{got} gigabytes a second between them."
                    + (" The paths are still full; nothing changes." if flat else
                       " Each new core still adds its share.")
                ),
                standard=(
                    f"{cores} cores: {got} GB/s delivered"
                    + (", flat at the sustained ceiling." if flat else
                       f", {cores} x {B_CORE_GBPS:g} GB/s; below the ceiling of {sustained} GB/s.")
                ),
                expert=f"{cores} cores: {got} GB/s." + (" Flat." if flat else " Linear."),
            )
            cost = 1
        out.append(_state(len(out), "scale", label, desc, per_socket=CHANNELS_PER_SOCKET,
                          mts=RDIMM_MTS, cores=cores, lit=full[:CHANNELS_PER_SOCKET] + cpu,
                          cycle_cost=cost))

    mr_peak = peak_gbps(CHANNELS_PER_SOCKET, MRDIMM_MTS)
    mr_pc = per_core(CHANNELS_PER_SOCKET, MRDIMM_MTS, CORES_PER_SOCKET)
    out.append(_state(
        len(out), "mrdimm-ghost",
        "Not on Dell's spec sheet: MRDIMM 8800",
        L(
            novice=(
                f"A what-if, drawn dashed because you cannot buy it. Intel "
                f"says this processor also works with a faster kind of "
                f"memory stick, MRDIMM, at 8,800 MT/s. With it each "
                f"processor could move at most {mr_peak} gigabytes a "
                f"second, {mr_pc:.2f} per core. That is the only way in these "
                f"numbers to raise each core's share. But Dell's R770AP "
                f"page lists only ordinary RDIMM memory, so this server is "
                f"not sold that way. The counters on this step stay at the "
                f"real build's values."
            ),
            standard=(
                f"Counterfactual, never an option: Intel lists MRDIMM 8800 "
                f"for the 6980P; Dell's R770AP page lists RDIMM only. At "
                f"8,800 MT/s the ceiling would be {mr_peak} GB/s a socket "
                f"and {mr_pc:.2f} GB/s a core. The build's own counters are "
                f"unchanged; the MRDIMM figures are shown beside them, "
                f"dashed."
            ),
            expert=f"Ghost: MRDIMM 8800 (Intel; not Dell) = {mr_peak} GB/s/socket, {mr_pc:.2f} GB/s/core.",
        ),
        per_socket=CHANNELS_PER_SOCKET, mts=RDIMM_MTS, cores=CORES_PER_SOCKET,
        lit=full[:CHANNELS_PER_SOCKET] + cpu, counterfactual=True, cycle_cost=2,
    ))
    return out
