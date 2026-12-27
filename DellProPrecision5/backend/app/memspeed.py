"""Pure arithmetic: what the module's speed costs against what paging costs
(DCI-330).

Two bounds settle the trade the upgrade trace describes in words.

**Speed.** Peak bandwidth on one bus scales with the transfer rate, so the
module's 8533 MT/s gives up at most ``1 - 8533 / 9600`` of the rate soldered
LPDDR5X reaches at 9600, and only for work that waits on memory the whole
time. Against the same soldered design's 16 GB configuration at 7467 MT/s the
module is the faster one.

**Capacity.** With 16 GB installed and 40 GB needed, 24 GB lives on the SSD.
One pass over the working set then reads 24 GB (best case) to all 40 GB
(the least-recently-used worst case for cyclic access) at page-fault rates
instead of from memory.

Sourced: 8533 MT/s (Dell, PW516261); 128 bits (iFixit, as ``fit.py``); 9600
and 7467 MT/s (the ``DellXPS14/`` twin, by value); 22,000 random 4 KB reads a
second at queue depth 1 (Samsung's 990 PRO data sheet, a typical PCIe Gen 4
drive, not the drive Dell fits). Estimates: the 1 GB/s page-fault rate, the
memory-bound shares of the example jobs, and the 40 GB working set. Peak
bandwidth is not achieved bandwidth; the ratios hold better than the GB/s.

No FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .anatomy import MEMORY_SPEED_MTPS, MODULE_SIZES_GB
from .engine import SOLDERED_PEER_MTPS, WORKING_SET_GB, paged_gb
from .fit import BUS_WIDTH_BITS
from .leveling import L
from .models import MemSpeedResponse, PassRow, SpeedPeer, WorkloadRow

# DellXPS14/backend/app/anatomy.py and catalog.py: "16 GB at 7467 MT/s in the
# base configuration, 32 or 64 GB at up to 9600 MT/s (Dell, via Windows
# Central)". Copied by value; twins do not import each other.
SOLDERED_BASE_MTPS = 7467
SOLDERED_BASE_GB = 16
SOLDERED_TOP_GB = 64

# Estimate: what the drive delivers to page faults when the system reads
# pages in clusters and keeps a few requests in flight.
SSD_FAULT_GB_S = 1.0
# Samsung 990 PRO data sheet: random read, QD 1, thread 1, 22K IOPS.
# https://download.semiconductor.samsung.com/resources/data-sheet/Samsung_NVMe_SSD_990_PRO_Datasheet_Rev.1.0.pdf
QD1_READ_IOPS = 22_000
PAGE_BYTES = 4096
#: One 4 KiB fault at a time: the slow end, about 0.09 GB/s.
SSD_QD1_GB_S = QD1_READ_IOPS * PAGE_BYTES / 1e9

# (label, share of the job's time spent waiting on memory, is an estimate)
WORKLOADS = (
    ("Compiling code", 0.05, True),
    ("Regenerating a CAD model", 0.3, True),
    ("A local language model producing tokens", 1.0, False),
)


def peak_gb_s(mtps: int, bus_bits: int = BUS_WIDTH_BITS) -> float:
    """Peak transfer rate: transfers a second times bytes per transfer."""
    return mtps * bus_bits / 8 / 1000


def speed_penalty(mtps: int, ref_mtps: int) -> float:
    """The share of the reference rate given up. Negative: ``mtps`` is faster."""
    return 1 - mtps / ref_mtps


def slowdown(m: float, mtps: int, ref_mtps: int) -> float:
    """How many times longer a job takes than at ``ref_mtps`` when it waits on
    memory for share ``m`` of its time there (Amdahl on the memory part)."""
    return 1 + m * (ref_mtps / mtps - 1)


def rate_loss(m: float, mtps: int, ref_mtps: int) -> float:
    """The same bound as a share of throughput lost: ``1 - 1 / slowdown``."""
    return 1 - 1 / slowdown(m, mtps, ref_mtps)


def pass_seconds(
    working_gb: float,
    resident_gb: float,
    mtps: int,
    ssd_gb_s: float = SSD_FAULT_GB_S,
    policy: str = "best",
) -> float:
    """Seconds for one read of the whole working set.

    ``best``: what is resident is read from memory, the rest from the drive.
    ``lru``: cyclic access under least-recently-used eviction, where every
    page has been evicted by the time it is wanted, so all of it comes from
    the drive. With nothing paged both are the memory time."""
    if policy not in ("best", "lru"):
        raise ValueError(f"unknown policy {policy!r}")
    resident = min(working_gb, resident_gb)
    paged = working_gb - resident
    if paged <= 0:
        return working_gb / peak_gb_s(mtps)
    if policy == "lru":
        return working_gb / ssd_gb_s
    return resident / peak_gb_s(mtps) + paged / ssd_gb_s


PEAK = peak_gb_s(MEMORY_SPEED_MTPS)
PENALTY_PERCENT = speed_penalty(MEMORY_SPEED_MTPS, SOLDERED_PEER_MTPS) * 100
GAIN_PERCENT = -speed_penalty(MEMORY_SPEED_MTPS, SOLDERED_BASE_MTPS) * 100
OLD_GB, NEW_GB = MODULE_SIZES_GB[0], MODULE_SIZES_GB[-1]
#: The yardstick every pass is compared with: this module after the upgrade.
REFERENCE_PASS_S = pass_seconds(WORKING_SET_GB, NEW_GB, MEMORY_SPEED_MTPS)
_BEST = pass_seconds(WORKING_SET_GB, OLD_GB, MEMORY_SPEED_MTPS)
_LRU = pass_seconds(WORKING_SET_GB, OLD_GB, MEMORY_SPEED_MTPS, policy="lru")
_BEST_X = _BEST / REFERENCE_PASS_S
_LRU_X = _LRU / REFERENCE_PASS_S
_PAGED = paged_gb(OLD_GB)

TITLE = L(
    standard="What the module's speed costs, and what paging costs",
    novice="A little slower than soldered memory, far faster than running short",
    plain="The speed given up, next to the cost of too little memory",
    technical="Transfer-rate penalty against paging penalty",
    expert="8533 vs 9600/7467, and vs paging",
)

INTRO = L(
    novice=(
        "Memory that can be unscrewed runs a little slower than the fastest "
        "memory that is soldered in place. How much slower? At the very most "
        f"{PENALTY_PERCENT:.1f} percent, and only for a job that does nothing "
        "but wait for memory. Now compare that with having too little memory. "
        f"This laptop's work needs {WORKING_SET_GB} GB. With a {OLD_GB} GB "
        f"card, {_PAGED} GB of it has to be kept on the storage drive and "
        "fetched back whenever it is wanted, and the drive is far slower "
        "than memory. Going through all the work once then takes roughly "
        f"{_BEST_X:.0f} to {_LRU_X:.0f} times as long (an estimate). So the "
        "speed you give up for a card you can swap is small, and the speed "
        "you get back by swapping in a bigger one is large."
    ),
    plain=(
        f"The removable module runs at {MEMORY_SPEED_MTPS} MT/s; the fastest "
        f"soldered memory in the XPS 14 twin runs at {SOLDERED_PEER_MTPS}. "
        f"That costs at most {PENALTY_PERCENT:.1f} percent of memory speed, "
        "and only for work that waits on memory all the time. Running short "
        f"costs far more: with {OLD_GB} GB installed and {WORKING_SET_GB} GB "
        f"needed, {_PAGED} GB sits on the SSD, and one pass over the work "
        f"takes about {_BEST_X:.0f} to {_LRU_X:.0f} times longer than it "
        "does from memory (an estimate)."
    ),
    standard=(
        f"Peak bandwidth scales with the transfer rate, so at "
        f"{MEMORY_SPEED_MTPS} MT/s the module gives up at most "
        f"{PENALTY_PERCENT:.1f} percent against soldered LPDDR5X at "
        f"{SOLDERED_PEER_MTPS}, and only for work that waits on memory all "
        f"the time. With {OLD_GB} GB installed and a {WORKING_SET_GB} GB "
        f"working set, {_PAGED} GB is paged to the SSD, and one pass over "
        f"the working set takes about {_BEST_X:.0f} to {_LRU_X:.0f} times "
        "longer than it does from memory (an estimate). The speed given up "
        "is at most a ninth; the speed gained by not paging is about a "
        "hundredfold."
    ),
    technical=(
        f"Rate penalty 1 − {MEMORY_SPEED_MTPS}/{SOLDERED_PEER_MTPS} = "
        f"{PENALTY_PERCENT:.1f} percent at a memory-bound share of 1, and "
        "proportionally less below it. Paging penalty for a "
        f"{WORKING_SET_GB} GB working set on {OLD_GB} GB: {_PAGED} to "
        f"{WORKING_SET_GB} GB read through page faults per pass, "
        f"{_BEST_X:.0f} to {_LRU_X:.0f} times the in-memory pass at an "
        f"assumed {SSD_FAULT_GB_S:.0f} GB/s."
    ),
    expert=(
        f"≤{PENALTY_PERCENT:.1f}% vs LPDDR5X-{SOLDERED_PEER_MTPS} (m = 1); "
        f"+{GAIN_PERCENT:.1f}% vs -{SOLDERED_BASE_MTPS}. Paging "
        f"{_PAGED}/{WORKING_SET_GB} GB: {_BEST_X:.0f}–{_LRU_X:.0f}× per pass "
        f"at {SSD_FAULT_GB_S:.0f} GB/s (est.)."
    ),
)

NOTE = L(
    novice=(
        "Where these numbers come from. The memory speeds are Dell's. The "
        "gigabytes-a-second figures are the most the memory could ever "
        "deliver, worked out by multiplying, and real programs get less; the "
        "percentages hold up better than the raw figures because both kinds "
        f"of memory fall short in the same way. The {SSD_FAULT_GB_S:.0f} GB "
        "a second for fetching work back from the drive is this twin's "
        "guess. A drive asked for one small piece at a time is much slower "
        f"than that: Samsung lists {QD1_READ_IOPS:,} such reads a second for "
        f"one common drive, about {SSD_QD1_GB_S:.2f} GB a second, and the "
        "last column shows the result. One more thing: the cheapest XPS 14 "
        f"has {SOLDERED_BASE_GB} GB of soldered memory at "
        f"{SOLDERED_BASE_MTPS} MT/s, and next to that this module is "
        f"{GAIN_PERCENT:.1f} percent faster, not slower."
    ),
    plain=(
        "The transfer rates are Dell's figures. Gigabytes a second are peak "
        "values from multiplication, not measurements, so trust the ratios "
        f"more than the totals. The {SSD_FAULT_GB_S:.0f} GB/s paging rate is "
        "an estimate; the last column uses a drive maker's own figure for "
        f"one small read at a time ({QD1_READ_IOPS:,} a second on a Samsung "
        f"990 PRO, about {SSD_QD1_GB_S:.2f} GB/s), which is the slow end. "
        f"The XPS 14's {SOLDERED_BASE_GB} GB configuration runs at "
        f"{SOLDERED_BASE_MTPS} MT/s, so at that size the module is "
        f"{GAIN_PERCENT:.1f} percent faster than its soldered peer."
    ),
    standard=(
        "Peak bandwidth is not achieved bandwidth: both designs reach a "
        "similar fraction of peak, so the ratios hold better than the GB/s. "
        f"The {SSD_FAULT_GB_S:.0f} GB/s page-fault rate is an estimate for "
        "clustered faults with a few requests in flight. One 4 KiB fault at "
        f"a time is far slower: Samsung's 990 PRO data sheet lists "
        f"{QD1_READ_IOPS:,} random reads a second at queue depth 1, about "
        f"{SSD_QD1_GB_S:.2f} GB/s, shown in the last column; it is a typical "
        "PCIe Gen 4 drive, not the one Dell fits. The memory-bound shares "
        "of compiling and CAD are estimates. The XPS 14 twin's "
        f"{SOLDERED_BASE_GB} GB configuration runs at {SOLDERED_BASE_MTPS} "
        f"MT/s, so at {SOLDERED_BASE_GB} GB the module is "
        f"{GAIN_PERCENT:.1f} percent faster than its soldered peer, and at "
        f"32 and 64 GB it is {PENALTY_PERCENT:.1f} percent slower. The "
        "table under \"Capacity buys fit\" asks a different question (a "
        "model file read in order, with 4 GB kept by the operating system) "
        "and uses a sequential 5 GB/s for it."
    ),
    technical=(
        f"Peak = MT/s × {BUS_WIDTH_BITS} bits / 8; ratios are exact, GB/s "
        f"are ceilings. Fault rate {SSD_FAULT_GB_S:.0f} GB/s is assumed "
        f"(clustered, QD above 1); QD 1 floor {SSD_QD1_GB_S:.2f} GB/s from "
        f"{QD1_READ_IOPS:,} IOPS × 4 KiB (Samsung 990 PRO data sheet, not "
        "Dell's drive). Best case reads the resident part from memory; the "
        "LRU case faults every page. Shares 0.05 and 0.3 are estimates. "
        f"Against soldered {SOLDERED_BASE_GB} GB at {SOLDERED_BASE_MTPS} the "
        f"module leads by {GAIN_PERCENT:.1f} percent. The fit table's 5 "
        "GB/s is sequential read of a model file, a different case."
    ),
    expert=(
        f"Peak ceilings at {BUS_WIDTH_BITS}-bit; ratios exact. Fault rate "
        f"{SSD_FAULT_GB_S:.0f} GB/s est.; QD1 floor {SSD_QD1_GB_S:.2f} GB/s "
        f"(990 PRO, {QD1_READ_IOPS // 1000}K IOPS). m = 0.05/0.3 est. "
        f"+{GAIN_PERCENT:.1f}% vs soldered-{SOLDERED_BASE_MTPS} at "
        f"{SOLDERED_BASE_GB} GB."
    ),
)


def _peer(label: str, capacity: str, mtps: int, this: bool = False) -> SpeedPeer:
    return SpeedPeer(
        label=label,
        capacity=capacity,
        mtps=mtps,
        peak_gb_per_s=round(peak_gb_s(mtps), 1),
        is_this_module=this,
        module_penalty_percent=round(
            speed_penalty(MEMORY_SPEED_MTPS, mtps) * 100, 1
        ),
    )


def _pass(
    label: str, memory_gb: int, mtps: int, soldered: bool, ssd_gb_s: float
) -> PassRow:
    best = pass_seconds(WORKING_SET_GB, memory_gb, mtps, ssd_gb_s, "best")
    lru = pass_seconds(WORKING_SET_GB, memory_gb, mtps, ssd_gb_s, "lru")
    paged = paged_gb(memory_gb)
    floor = (
        pass_seconds(WORKING_SET_GB, memory_gb, mtps, SSD_QD1_GB_S, "lru")
        if paged
        else None
    )
    return PassRow(
        label=label,
        memory_gb=memory_gb,
        mtps=mtps,
        soldered=soldered,
        paged_gb=paged,
        seconds_best=round(best, 2),
        seconds_lru=round(lru, 2),
        times_slower_best=round(best / REFERENCE_PASS_S, 1),
        times_slower_lru=round(lru / REFERENCE_PASS_S, 1),
        seconds_one_fault_at_a_time=None if floor is None else round(floor),
        estimate=paged > 0,
    )


def memspeed(ssd_gb_s: float = SSD_FAULT_GB_S) -> MemSpeedResponse:
    """Both bounds as rows. ``ssd_gb_s`` moves only the paged rows."""
    return MemSpeedResponse(
        title=TITLE,
        intro=INTRO,
        note=NOTE,
        module_mtps=MEMORY_SPEED_MTPS,
        bus_bits=BUS_WIDTH_BITS,
        working_set_gb=WORKING_SET_GB,
        ssd_fault_gb_per_s=ssd_gb_s,
        ssd_fault_rate_is_default=ssd_gb_s == SSD_FAULT_GB_S,
        ssd_one_fault_gb_per_s=round(SSD_QD1_GB_S, 3),
        reference_pass_seconds=round(REFERENCE_PASS_S, 2),
        peers=[
            _peer("This module (LPCAMM2)", "16, 32 or 64 GB", MEMORY_SPEED_MTPS, True),
            _peer("XPS 14, soldered", "32 or 64 GB", SOLDERED_PEER_MTPS),
            _peer("XPS 14, soldered", "16 GB", SOLDERED_BASE_MTPS),
        ],
        workloads=[
            WorkloadRow(
                label=label,
                memory_share=m,
                share_is_estimate=est,
                times_longer=round(
                    slowdown(m, MEMORY_SPEED_MTPS, SOLDERED_PEER_MTPS), 4
                ),
                rate_loss_percent=round(
                    rate_loss(m, MEMORY_SPEED_MTPS, SOLDERED_PEER_MTPS) * 100, 1
                ),
            )
            for label, m, est in WORKLOADS
        ],
        passes=[
            _pass(f"This module, {OLD_GB} GB (before)", OLD_GB, MEMORY_SPEED_MTPS, False, ssd_gb_s),
            _pass(f"This module, {NEW_GB} GB (after)", NEW_GB, MEMORY_SPEED_MTPS, False, ssd_gb_s),
            _pass(f"Soldered {SOLDERED_BASE_GB} GB at {SOLDERED_BASE_MTPS}", SOLDERED_BASE_GB, SOLDERED_BASE_MTPS, True, ssd_gb_s),
            _pass(f"Soldered {SOLDERED_TOP_GB} GB at {SOLDERED_PEER_MTPS}", SOLDERED_TOP_GB, SOLDERED_PEER_MTPS, True, ssd_gb_s),
        ],
    )
