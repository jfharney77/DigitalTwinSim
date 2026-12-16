"""Server-anatomy data: the Dell PowerEdge R770AP, drawn as a block map.

The layout is data: regions in a normalized space the frontend renders as
SVG. It is a logical top view, not a photograph. Read it from the top (the
rear) to the bottom (the front): power supplies at either end of the rear
with the five PCIe slots, the OCP cards, the BOSS boot device and the
DC-SCM management card between them; the two sockets in the middle, each
with its twelve DIMM slots, six either side; the six fans; the drive bays.

The geometry lesson, pinned by tests: every slot stands alone. There are no
pairs, because each slot is a channel. The R770's eight-channels-of-two
layout is in the per-socket table, not drawn on this map.

The slot labels (A1 to A12 for socket 1, B1 to B12 for socket 2) and the
six-either-side arrangement are the twin's: Dell's slot-location figure for
the R770AP was not read.
"""

from __future__ import annotations

from .engine import R770_GBPS_PER_CORE, SOCKET_LETTERS, slot_id
from .leveling import L
from .memory import (
    AVX_CLOCK_GHZ,
    CHANNELS_PER_SOCKET,
    CORES_PER_SOCKET,
    ETA,
    MAX_CAPACITY_GB,
    MRDIMM_MTS,
    RDIMM_MTS,
    SLOTS_TOTAL,
    TRACE_DIMM_GB,
    peak_gbps,
    per_core,
    rooflines,
)
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat

__all__ = ["ANATOMY", "POPULATE_INTRO", "POPULATE_INTRO_TITLE",
           "ROOFLINE_TITLE", "ROOFLINE_TEXT", "ROOFLINE_ESTIMATE_NOTE", "SLOT_W", "SLOT_GAP", "SOCKET_X"]

WIDTH = 112.0
HEIGHT = 60.0

SLOT_W = 2.6
SLOT_GAP = 0.5
SLOT_Y = 15.0
SLOT_H = 26.0
CPU_W = 14.0
CPU_PAD = 0.8
#: Left edge of each socket's block (six slots, the processor, six slots).
SOCKET_X = (2.0, 58.2)
_BANK = 6 * SLOT_W + 5 * SLOT_GAP

_PEAK = peak_gbps(CHANNELS_PER_SOCKET, RDIMM_MTS)
_PER_CORE = per_core(CHANNELS_PER_SOCKET, RDIMM_MTS, CORES_PER_SOCKET)


def _slot_x(socket: int, channel: int) -> float:
    base = SOCKET_X[socket - 1]
    i = channel - 1
    if i < 6:
        return round(base + i * (SLOT_W + SLOT_GAP), 2)
    return round(base + _BANK + CPU_PAD + CPU_W + CPU_PAD + (i - 6) * (SLOT_W + SLOT_GAP), 2)


def cpu_x(socket: int) -> float:
    return round(SOCKET_X[socket - 1] + _BANK + CPU_PAD, 2)


def _slot_region(socket: int, channel: int) -> ServerRegion:
    letter = SOCKET_LETTERS[socket - 1]
    return ServerRegion(
        id=slot_id(socket, channel),
        kind="dimm",
        label=f"{letter}{channel}",
        x=_slot_x(socket, channel),
        y=SLOT_Y,
        w=SLOT_W,
        h=SLOT_H,
        description=L(
            novice=(
                f"Memory slot {letter}{channel}, beside processor {socket}. "
                f"It is wired as a path of its own, called a channel, to "
                f"that processor: no other slot shares it. So a stick here "
                f"always runs at full speed, and there is never a second "
                f"slot on this path to fill for more memory."
            ),
            standard=(
                f"DIMM slot {letter}{channel}: channel {channel} of socket "
                f"{socket}'s twelve, and the only slot on it. One DIMM per "
                f"channel at up to {RDIMM_MTS:,} MT/s, {peak_gbps(1, RDIMM_MTS)} "
                f"GB/s ceiling for the channel."
            ),
            expert=f"{letter}{channel}: socket {socket}, channel {channel}, 1DPC, {peak_gbps(1, RDIMM_MTS)} GB/s.",
        ),
    )


def _cpu_region(socket: int) -> ServerRegion:
    return ServerRegion(
        id=f"cpu-{socket}", kind="cpu", label=f"Xeon 6 · {socket}",
        x=cpu_x(socket), y=17, w=CPU_W, h=22,
        description=L(
            novice=(
                f"Processor {socket}: the part that computes. It can have up "
                f"to 128 cores, and twelve paths to memory, six drawn on each "
                f"side of it. Twelve paths is half again as many as the "
                f"ordinary R770's eight, and 128 cores is half again as many "
                f"as its 86, so each core's share of memory traffic comes out "
                f"almost the same."
            ),
            standard=(
                f"Socket {socket}: an Intel Xeon 6 6900-series P-core "
                f"processor, up to {CORES_PER_SOCKET} cores (Dell). Intel's "
                f"6980P page gives 12 memory channels, DDR5 6,400 MT/s or "
                f"MRDIMM 8,800 MT/s, 96 PCIe lanes and a 500 W TDP. Ceiling "
                f"{_PEAK} GB/s a socket at 6,400 MT/s, {_PER_CORE:.2f} GB/s a "
                f"core at 128 cores."
            ),
            expert=f"Xeon 6 6900P, to 128C, 500 W (6980P); 12ch DDR5-6400: {_PEAK} GB/s, {_PER_CORE:.2f} GB/s/core.",
        ),
    )


def _rear(id_: str, kind: str, label: str, x: float, w: float, novice: str, standard: str,
          expert: str, y: float = 2, h: float = 10) -> ServerRegion:
    return ServerRegion(id=id_, kind=kind, label=label, x=x, y=y, w=w, h=h,
                        description=L(novice=novice, standard=standard, expert=expert))


ANATOMY = ServerAnatomy(
    id="poweredge-r770ap",
    name="Dell PowerEdge R770AP · 2U two-socket server",
    vendor="Dell Technologies + Intel",
    form_factor="2U rack server, two sockets",
    generation="17th-generation PowerEdge, Intel Xeon 6 6900-series P-core",
    year=2025,
    width=WIDTH,
    height=HEIGHT,
    overview=L(
        novice=(
            "This is a rack server, two rack units tall, with two large "
            "processors of up to 128 cores each. The letters AP stand for "
            "Advanced Performance, and the advance is in memory paths. "
            "Memory sticks plug into slots, and each slot connects to its "
            "processor through a path called a channel. On the ordinary "
            "R770 each processor has eight channels with two slots on each, "
            "so two sticks can share a path. On the AP each processor has "
            "twelve channels with one slot each: 24 slots, 24 paths, and "
            "never a shared one. That means more traffic can flow to each "
            "processor, one and a half times as much. It does not mean more "
            "room: the most memory you can fit is 3 TB, less than the "
            "R770's. And because the AP's processors also have more cores, "
            "each core's share of that traffic comes out almost exactly "
            "where the R770's was. The AP makes a whole processor faster at "
            "memory-hungry work; it does not make one core faster."
        ),
        standard=(
            "The Dell PowerEdge R770AP is a 2U two-socket server on Intel "
            "Xeon 6 6900-series P-core processors, up to 128 cores each. "
            "Each socket has twelve DDR5 channels and the board gives each "
            "one slot: 24 slots, RDIMM only, up to 6,400 MT/s, 3 TB "
            "maximum. The one idea: the AP buys channels, not capacity. Its "
            f"ceiling per socket is 12 x 6,400 MT/s x 8 bytes = {_PEAK} "
            "GB/s, 1.5 times the R770 twin's 409.6 at eight channels. Its "
            "cores rose 1.49 times, from 86 to 128, so the ceiling per core "
            f"is {_PER_CORE:.2f} GB/s against the R770's {R770_GBPS_PER_CORE:.2f}. "
            "Intel lists MRDIMM 8,800 MT/s for the 6980P; Dell's R770AP "
            "page lists RDIMM only, so the twin draws MRDIMM as a dashed "
            "counterfactual and never as an option. Bandwidth figures are "
            "arithmetic ceilings; the per-core pull, the sustained share of "
            "peak and the FLOP ceiling are labelled estimates."
        ),
        expert=(
            f"R770AP: 2U 2S Xeon 6 6900P (to 128C). 12ch x 1DPC a socket, "
            f"24 slots, RDIMM 6,400, 3 TB. {_PEAK} GB/s/socket (1.5x R770), "
            f"{_PER_CORE:.2f} GB/s/core (R770 {R770_GBPS_PER_CORE:.2f}). MRDIMM 8800 "
            f"not on Dell's page."
        ),
    ),
    regions=[
        _rear("psu-1", "power", "PSU 1", 2, 12,
              "One of the two power supplies at the back. Either can run the server alone.",
              "Power supply 1. Dell lists 1,500 W, 1,800 W, 2,400 W and 3,200 W Titanium hot-swap redundant supplies.",
              "PSU 1 of 2: 1,500 to 3,200 W Titanium."),
        _rear("pcie-slots", "riser", "Five PCIe Gen5 x16", 16, 30,
              "Up to five places for plug-in cards at the back, such as network cards. The AP takes no graphics cards.",
              "Up to five x16 PCIe Gen5 slots (Dell: slots 2, 3, 5, 7 and 9, half length). Dell lists GPU as N/A.",
              "5x PCIe Gen5 x16 (slots 2, 3, 5, 7, 9); no GPU."),
        _rear("ocp", "network", "OCP 3.0 × 2", 48, 14,
              "Up to two network cards in a standard small size called OCP 3.0.",
              "Up to two OCP NIC 3.0 cards (optional).",
              "Up to 2x OCP 3.0."),
        _rear("boss", "boot", "BOSS-N1", 64, 12,
              "A small holder for two drives the server starts from, kept apart from the data drives.",
              "BOSS-N1 DC-MHS: hardware RAID 1 over two M.2 NVMe SSDs, for boot.",
              "BOSS-N1 DC-MHS, RAID 1, 2x M.2 NVMe."),
        _rear("idrac", "management", "iDRAC10", 78, 16,
              "A small separate computer that lets someone far away check on the server and switch it on.",
              "iDRAC10, the baseboard management controller.",
              "iDRAC10 BMC."),
        _rear("psu-2", "power", "PSU 2", 96, 14,
              "The second power supply, at the other end of the back.",
              "Power supply 2, redundant with PSU 1, hot-swap.",
              "PSU 2 of 2, redundant."),
        *[_slot_region(1, c) for c in range(1, 7)],
        _cpu_region(1),
        *[_slot_region(1, c) for c in range(7, CHANNELS_PER_SOCKET + 1)],
        *[_slot_region(2, c) for c in range(1, 7)],
        _cpu_region(2),
        *[_slot_region(2, c) for c in range(7, CHANNELS_PER_SOCKET + 1)],
        _rear("fans", "cooling", "Six hot-swap fans · air only", 2, 108,
              "A row of up to six fans pulling air from front to back. The server is air-cooled only: two 500 W processors, if the top part is fitted, are cooled by these fans.",
              "Up to six hot-swap fans; Dell lists air cooling only. With the 500 W 6980P in both sockets, 1,000 W of processors leave in air. Dell publishes no thermal restriction for it on the pages read.",
              "Up to 6 hot-swap fans; air only; up to 2 x 500 W CPUs.",
              y=44, h=6),
        _rear("drive-bays", "storage", "Front bays · up to 32 E3.S or 16 × 2.5-inch NVMe", 2, 108,
              "The drive bays at the front, where data is stored. Every bay takes a fast flash drive that plugs straight into the processors.",
              "Up to 16 x 2.5-inch Gen5 NVMe (245.76 TB) or up to 32 x E3.S Gen5 NVMe (491.52 TB); PERC H975i Front DC-MHS.",
              "16x U.2 Gen5 (245.76 TB) or 32x E3.S Gen5 (491.52 TB).",
              y=52, h=6),
    ],
    stats=[
        Stat(label="Form factor", value="2U rack: 86.80 mm high, 482.00 mm wide, 802.40 mm deep with bezel; up to 29.30 kg"),
        Stat(label="Processors", value="Two Intel Xeon 6 6900-series P-core, up to 128 cores each"),
        Stat(label="Memory channels", value=f"{CHANNELS_PER_SOCKET} DDR5 channels a socket, one slot each: every slot is a channel"),
        Stat(label="DIMM slots", value=f"{SLOTS_TOTAL} DDR5 slots, RDIMM only, up to {RDIMM_MTS:,} MT/s, {MAX_CAPACITY_GB // 1024} TB maximum"),
        Stat(label="Ceiling per socket", value=f"{_PEAK} GB/s (12 x 6,400 MT/s x 8 bytes): 1.5 x the R770 twin's 409.6"),
        Stat(label="Ceiling per core", value=f"{_PER_CORE:.2f} GB/s at 128 cores; the R770 twin's is {R770_GBPS_PER_CORE:.2f} at 86"),
        Stat(label="MRDIMM (not offered)", value=f"Intel lists MRDIMM {MRDIMM_MTS:,} for the 6980P; Dell's R770AP page lists RDIMM only"),
        Stat(label="This twin's build", value=f"{SLOTS_TOTAL} x {TRACE_DIMM_GB} GB RDIMM: Dell's 3 TB over 24 slots. Dell's page names no module size"),
        Stat(label="Expansion", value="Up to five PCIe Gen5 x16 slots; up to two OCP 3.0; no GPU"),
        Stat(label="Drives", value="Up to 16 x 2.5-inch Gen5 NVMe or 32 x E3.S Gen5 NVMe; BOSS-N1 DC-MHS"),
        Stat(label="Power", value="1,500, 1,800, 2,400 or 3,200 W Titanium, hot-swap redundant"),
        Stat(label="Cooling", value="Up to six hot-swap fans; air only"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="Dell: PowerEdge R770AP product page (two Xeon 6 6900-series P-core up to 128 cores, 24 DDR5 slots, RDIMM 3 TB, up to 6400 MT/s, drives, PCIe, fans, PSUs, dimensions)",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-r770ap",
        ),
        SourceLink(
            label="Intel: Xeon 6980P specifications (128 cores, 2.0 GHz base, 3.2 GHz all-core turbo, 500 W, 12 memory channels, DDR5 6400 and MRDIMM 8800, 96 PCIe lanes, two AVX-512 FMA units)",
            url="https://www.intel.com/content/www/us/en/products/sku/240777/intel-xeon-6980p-processor-504m-cache-2-00-ghz/specifications.html",
        ),
        SourceLink(
            label="Dell: PowerEdge R770AP spec sheet (not opened: the server returned 403; nothing in this twin rests on it)",
            url="https://www.delltechnologies.com/asset/en-uk/products/servers/technical-support/poweredge-r770ap-spec-sheet.pdf",
        ),
    ],
)


POPULATE_INTRO_TITLE = L(
    novice="More paths to memory, not more room",
    standard="The AP buys channels, not capacity",
    expert="R770AP: 1DPC fill, triad, MRDIMM",
)

POPULATE_INTRO = L(
    novice=(
        "This server has two processors, each with twelve paths to memory "
        "and one slot on each path. Follow it as the slots fill, the memory "
        "is tested, and then a memory-hungry test program runs on more and "
        "more cores of one processor. Watch two things. Each processor can "
        "move half again as much data as the ordinary R770's, but each core "
        "gets almost the same share. And past about forty cores the paths "
        "are full: more cores make this kind of job no faster."
    ),
    standard=(
        f"Two Xeon 6 6900-series sockets, twelve DDR5 channels each, one "
        f"slot per channel. The trace fills the 24 slots with {TRACE_DIMM_GB} "
        f"GB RDIMMs to Dell's 3 TB, trains them at 6,400 MT/s ({_PEAK} GB/s "
        f"a socket, {_PER_CORE:.2f} a core against the R770's "
        f"{R770_GBPS_PER_CORE:.2f}), then runs a triad-like kernel on socket 1 "
        f"from 1 to 128 cores and shows where it stops gaining. Last, the "
        f"MRDIMM 8,800 counterfactual, dashed: Intel lists it, Dell's page "
        f"does not. Peaks are arithmetic; delivered bandwidth rests on two "
        f"labelled estimates."
    ),
    expert=(
        f"0 to 24 DIMMs at 1DPC, train at 6,400 ({_PEAK} GB/s/socket, "
        f"{_PER_CORE:.2f}/core), triad 1 to 128 cores (knee ~41, est.), MRDIMM ghost."
    ),
)


# The roofline chart's copy (TI-111). Every number comes from app/memory.py.
_ROOFS = {r.id: r for r in rooflines()}
_AP, _R770 = _ROOFS["r770ap"], _ROOFS["r770"]
_SLOPE_X = f"{_AP.sustained_gbps / _R770.sustained_gbps:.2f}"
_FLAT_X = f"{_AP.peak_gflops / _R770.peak_gflops:.2f}"
_RIDGE_AP = f"{_AP.ridge_flop_per_byte:.2f}"
_RIDGE_R770 = f"{_R770.ridge_flop_per_byte:.2f}"
_RIDGE_MR = f"{_ROOFS['mrdimm'].ridge_flop_per_byte:.2f}"

ROOFLINE_TITLE = L(
    novice="At the same clock speed, about one and a half times an R770 processor at every kind of job",
    standard="At equal all-core clocks, about 1.5 times an R770 socket for every kind of work",
    expert="Equal clocks: parallel roofs, ridge unmoved",
)

ROOFLINE_TEXT = L(
    novice=(
        "The chart shows the most one processor can do, for jobs that range "
        "from mostly fetching data (left) to mostly calculating (right). The "
        "sloped part of each line is the limit set by memory, and the flat "
        "part is the limit set by the cores. This processor has more paths to "
        f"memory, which lifts the slope {_SLOPE_X} times over the R770's, and "
        f"more cores, which lift the flat part {_FLAT_X} times. Both grew "
        "together, so the two lines run side by side. It would be a mistake "
        "to think this server is only for jobs that wait on memory: it is a "
        "bigger processor with the same mix, so the same work needs fewer "
        "processors. The chart is a simple model and leaves out things such "
        "as the delay in reaching memory."
    ),
    standard=(
        "Each roof is the most one socket can do at a given arithmetic "
        "intensity (FLOP per byte moved): bandwidth on the slope, arithmetic "
        "on the flat. Twelve channels against eight raise the slope "
        f"{_SLOPE_X} times; 128 cores against 86 raise the flat {_FLAT_X} "
        "times. Both grew together, so the ridge where slope turns to flat "
        f"stays put: {_RIDGE_R770} FLOP/byte on the R770, {_RIDGE_AP} on the "
        "AP. The AP is not a specialist for memory-bound work. It is a bigger "
        "socket with the same balance, so the same work takes fewer sockets. "
        f"Only MRDIMM would move the ridge, to {_RIDGE_MR}, and Dell's R770AP "
        "page does not list it. A roofline leaves out latency and traffic "
        "between sockets."
    ),
    expert=(
        f"Slope {_SLOPE_X}x, flat {_FLAT_X}x; ridge {_RIDGE_R770} to {_RIDGE_AP}. "
        f"MRDIMM ghost: {_RIDGE_MR}."
    ),
)

ROOFLINE_ESTIMATE_NOTE = L(
    novice=(
        f"Two inputs are our estimates, not published figures: a clock of "
        f"{AVX_CLOCK_GHZ:.1f} GHz on every core of both processors, and memory "
        f"delivering {ETA:.0%} of its arithmetic peak."
    ),
    standard=(
        f"Estimates: {AVX_CLOCK_GHZ:.1f} GHz all-core AVX-512 clock, applied to "
        f"the R770's 86-core part as well as the AP's, and {ETA:.0%} of peak "
        "bandwidth sustained. The efficiency cancels in the ratio; the clock "
        "does not."
    ),
    expert=f"Est.: {AVX_CLOCK_GHZ:.1f} GHz both parts; eta {ETA:g} (cancels).",
)
